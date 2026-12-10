/* Gerenciador IndexedDB, Cache API e sincronização PWA (US07) — zero inline JS (CSP safe). */

(() => {
  const DB_NAME = "nheengatupi_offline_db";
  const DB_VERSION = 1;
  const STORE_PACKAGES = "packages";
  const STORE_SYNC = "pending_sync";
  const AUDIO_CACHE = "nheengatupi-audio-v1";

  function openOfflineDb() {
    return new Promise((resolve, reject) => {
      if (!("indexedDB" in window)) {
        reject(new Error("Este navegador não suporta armazenamento local IndexedDB."));
        return;
      }
      const req = window.indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = (event) => {
        const db = event.target.result;
        if (!db.objectStoreNames.contains(STORE_PACKAGES)) {
          db.createObjectStore(STORE_PACKAGES, { keyPath: "lesson_id" });
        }
        if (!db.objectStoreNames.contains(STORE_SYNC)) {
          db.createObjectStore(STORE_SYNC, { keyPath: "lesson_id" });
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error || new Error("Falha ao abrir banco local."));
    });
  }

  async function idbGetAll(storeName) {
    const db = await openOfflineDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(storeName, "readonly");
      const req = tx.objectStore(storeName).getAll();
      req.onsuccess = () => resolve(req.result || []);
      req.onerror = () => reject(req.error);
    });
  }

  async function idbGet(storeName, key) {
    const db = await openOfflineDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(storeName, "readonly");
      const req = tx.objectStore(storeName).get(key);
      req.onsuccess = () => resolve(req.result || null);
      req.onerror = () => reject(req.error);
    });
  }

  async function idbPut(storeName, value) {
    const db = await openOfflineDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(storeName, "readwrite");
      tx.objectStore(storeName).put(value);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error || new Error("Falha ao gravar no armazenamento local."));
    });
  }

  async function idbDelete(storeName, key) {
    const db = await openOfflineDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(storeName, "readwrite");
      tx.objectStore(storeName).delete(key);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  }

  function getCsrfToken() {
    const meta = document.getElementById("offline-csrf-token");
    return meta ? meta.value : "";
  }

  function setStatusBanner(message, tone = "info") {
    const banner = document.getElementById("offline-status-banner");
    if (!banner) return;
    banner.textContent = message;
    banner.dataset.tone = tone;
    banner.hidden = false;
  }

  function updateNetworkIndicator() {
    const pill = document.getElementById("offline-network-state");
    if (!pill) return;
    if (navigator.onLine) {
      pill.textContent = "Conectado (online)";
      pill.className = "badge badge-success";
    } else {
      pill.textContent = "Sem internet (modo offline)";
      pill.className = "badge badge-warning";
    }
  }

  async function cacheAudiosOrThrow(audioUrls) {
    if (!Array.isArray(audioUrls) || audioUrls.length === 0 || !("caches" in window)) {
      return;
    }
    const cache = await caches.open(AUDIO_CACHE);
    for (const url of audioUrls) {
      const resp = await fetch(url, { credentials: "same-origin" });
      if (!resp.ok) {
        throw new Error(`Falha ao baixar áudio validado (${resp.status}).`);
      }
      await cache.put(url, resp);
    }
  }

  async function downloadLessonPackage(lessonId) {
    setStatusBanner("Baixando e validando pacote para estudo offline...", "info");
    try {
      const resp = await fetch(`/offline/lessons/${lessonId}/package.json`, {
        credentials: "same-origin"
      });
      if (!resp.ok) {
        const errPayload = await resp.json().catch(() => ({}));
        throw new Error(errPayload.detail || `Não foi possível baixar a lição (${resp.status}).`);
      }
      const pkg = await resp.json();
      if (pkg.validation_status !== "validado") {
        throw new Error("Pacote recusado: apenas conteúdo validado pode ser salvo offline.");
      }

      await cacheAudiosOrThrow(pkg.audio_urls);
      const encodedSize = new TextEncoder().encode(JSON.stringify(pkg)).length;
      pkg.stored_at = new Date().toISOString();
      pkg.package_size_bytes = encodedSize;

      // Marca como disponível apenas após gravação local bem-sucedida.
      await idbPut(STORE_PACKAGES, pkg);

      const logResp = await fetch("/offline/logs", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          csrf_token: getCsrfToken(),
          lesson_id: pkg.lesson_id,
          content_version: pkg.content_version,
          package_size_bytes: encodedSize
        })
      });
      if (!logResp.ok) {
        throw new Error("Pacote salvo no navegador, mas não foi possível registrar log no servidor.");
      }

      setStatusBanner(`Lição "${pkg.title}" disponível para estudo offline.`, "success");
      await refreshLocalBadges();
    } catch (err) {
      await idbDelete(STORE_PACKAGES, lessonId).catch(() => undefined);
      setStatusBanner(err.message || "Falha ao baixar lição offline.", "error");
    }
  }

  async function removeLessonPackage(lessonId) {
    try {
      const removedPkg = await idbGet(STORE_PACKAGES, lessonId);
      await idbDelete(STORE_PACKAGES, lessonId);
      if (removedPkg && Array.isArray(removedPkg.audio_urls) && "caches" in window) {
        const remainingPackages = await idbGetAll(STORE_PACKAGES).catch(() => []);
        const retainedUrls = new Set();
        for (const pkg of remainingPackages) {
          for (const url of pkg.audio_urls || []) {
            retainedUrls.add(url);
          }
        }
        const audioCache = await caches.open(AUDIO_CACHE);
        for (const url of removedPkg.audio_urls) {
          if (!retainedUrls.has(url)) {
            await audioCache.delete(url);
          }
        }
      }
      if (navigator.onLine) {
        await fetch(`/offline/logs/${lessonId}/remove`, {
          method: "POST",
          credentials: "same-origin",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ csrf_token: getCsrfToken() })
        });
      }
      const reader = document.getElementById("offline-reader-panel");
      if (reader && reader.dataset.lessonId === lessonId) {
        reader.hidden = true;
      }
      setStatusBanner("Pacote e mídias associadas removidos do armazenamento local.", "info");
      await refreshLocalBadges();
    } catch (err) {
      setStatusBanner(err.message || "Não foi possível remover o pacote local.", "error");
    }
  }

  async function queueOfflineProgress(pkg, statusValue, stepOrder) {
    const existing = await idbGet(STORE_SYNC, pkg.lesson_id).catch(() => null);
    const preservedStatus =
      existing && existing.status === "completed" ? "completed" : statusValue;
    const preservedStep = Math.max(
      existing && existing.last_step_order ? existing.last_step_order : 1,
      stepOrder
    );
    await idbPut(STORE_SYNC, {
      lesson_id: pkg.lesson_id,
      lesson_title: pkg.title,
      content_version: pkg.content_version,
      status: preservedStatus,
      last_step_order: preservedStep,
      client_updated_at: new Date().toISOString()
    });
    await refreshPendingSyncList();
  }

  function renderOfflineReader(pkg, initialStepIndex = 0) {
    const panel = document.getElementById("offline-reader-panel");
    const titleEl = document.getElementById("offline-reader-title");
    const metaEl = document.getElementById("offline-reader-meta");
    const stepBox = document.getElementById("offline-reader-step");
    const vocabBox = document.getElementById("offline-reader-vocab");
    const controlsBox = document.getElementById("offline-reader-controls");
    if (!panel || !titleEl || !metaEl || !stepBox || !vocabBox || !controlsBox) return;

    const steps = Array.isArray(pkg.steps) ? pkg.steps : [];
    const total = steps.length;
    const idx = Math.max(0, Math.min(initialStepIndex, Math.max(total - 1, 0)));
    const active = steps[idx];

    panel.hidden = false;
    panel.dataset.lessonId = pkg.lesson_id;
    titleEl.textContent = `${pkg.title} (Leitor offline)`;
    metaEl.textContent = `Versão ${pkg.content_version} • Fonte: ${pkg.source_reference} • Status: ${pkg.validation_status}`;

    stepBox.innerHTML = "";
    if (active) {
      const h = document.createElement("h3");
      h.textContent = `Etapa ${idx + 1} de ${total}: ${active.title}`;
      stepBox.appendChild(h);

      if (active.tupi_term) {
        const term = document.createElement("p");
        term.className = "tupi-highlight";
        term.textContent = `${active.tupi_term}${active.portuguese_meaning ? ` — ${active.portuguese_meaning}` : ""}`;
        stepBox.appendChild(term);
      }

      const body = document.createElement("p");
      body.textContent = active.content_body;
      stepBox.appendChild(body);

      if (active.audio_available && active.audio_url) {
        const audio = document.createElement("audio");
        audio.controls = true;
        audio.src = active.audio_url;
        stepBox.appendChild(audio);
      } else if (active.audio_notice) {
        const notice = document.createElement("p");
        notice.className = "muted";
        notice.textContent = active.audio_notice;
        stepBox.appendChild(notice);
      }
    } else {
      const empty = document.createElement("p");
      empty.textContent = "Esta lição offline ainda não possui etapas cadastradas.";
      stepBox.appendChild(empty);
    }

    vocabBox.innerHTML = "";
    const words = Array.isArray(pkg.vocabulary) ? pkg.vocabulary : [];
    if (words.length > 0) {
      const vh = document.createElement("h4");
      vh.textContent = "Vocabulário validado da lição";
      vocabBox.appendChild(vh);
      const ul = document.createElement("ul");
      for (const word of words) {
        const li = document.createElement("li");
        li.textContent = `${word.word_tupi}: ${word.translation_pt} (${word.source_reference})`;
        if (word.audio_available && word.audio_url) {
          const audio = document.createElement("audio");
          audio.controls = true;
          audio.src = word.audio_url;
          li.appendChild(document.createElement("br"));
          li.appendChild(audio);
        } else if (word.audio_notice) {
          const note = document.createElement("small");
          note.className = "muted";
          note.textContent = ` — ${word.audio_notice}`;
          li.appendChild(note);
        }
        ul.appendChild(li);
      }
      vocabBox.appendChild(ul);
    }

    controlsBox.innerHTML = "";
    if (idx > 0) {
      const prevBtn = document.createElement("button");
      prevBtn.type = "button";
      prevBtn.className = "btn btn-secondary";
      prevBtn.textContent = "Etapa anterior";
      prevBtn.addEventListener("click", async () => {
        await queueOfflineProgress(pkg, "in_progress", idx);
        renderOfflineReader(pkg, idx - 1);
      });
      controlsBox.appendChild(prevBtn);
    }

    if (idx + 1 < total) {
      const nextBtn = document.createElement("button");
      nextBtn.type = "button";
      nextBtn.className = "btn btn-primary";
      nextBtn.textContent = "Próxima etapa (salvar offline)";
      nextBtn.addEventListener("click", async () => {
        await queueOfflineProgress(pkg, "in_progress", idx + 2);
        renderOfflineReader(pkg, idx + 1);
      });
      controlsBox.appendChild(nextBtn);
    }

    const doneBtn = document.createElement("button");
    doneBtn.type = "button";
    doneBtn.className = "btn btn-primary";
    doneBtn.textContent = "Concluir lição offline";
    doneBtn.addEventListener("click", async () => {
      await queueOfflineProgress(pkg, "completed", Math.max(total, 1));
      setStatusBanner(
        `Conclusão da lição "${pkg.title}" salva na fila de sincronização.`,
        "success"
      );
    });
    controlsBox.appendChild(doneBtn);
  }

  async function openOfflineReader(lessonId) {
    const pkg = await idbGet(STORE_PACKAGES, lessonId);
    if (!pkg) {
      setStatusBanner(
        "Esta lição ainda não foi baixada para este navegador. Faça o download antes de abrir offline.",
        "error"
      );
      return;
    }
    const pending = await idbGet(STORE_SYNC, lessonId).catch(() => null);
    const startIdx = pending && pending.last_step_order ? pending.last_step_order - 1 : 0;
    renderOfflineReader(pkg, startIdx);
  }

  async function syncPendingProgress() {
    if (!navigator.onLine) {
      setStatusBanner("Você está sem internet. A fila local será enviada quando reconectar.", "warning");
      return;
    }
    const items = await idbGetAll(STORE_SYNC);
    if (items.length === 0) {
      setStatusBanner("Nenhuma alteração offline pendente para sincronizar.", "info");
      return;
    }

    try {
      const resp = await fetch("/offline/sync", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          csrf_token: getCsrfToken(),
          items: items.map((item) => ({
            lesson_id: item.lesson_id,
            content_version: item.content_version,
            status: item.status,
            last_step_order: item.last_step_order,
            client_updated_at: item.client_updated_at
          }))
        })
      });
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        throw new Error(err.detail || `Erro ao sincronizar (${resp.status}).`);
      }
      const result = await resp.json();
      for (const item of items) {
        await idbDelete(STORE_SYNC, item.lesson_id);
      }

      const logList = document.getElementById("offline-sync-results");
      if (logList) {
        logList.innerHTML = "";
        for (const r of result.results || []) {
          const li = document.createElement("li");
          li.textContent = `${r.lesson_slug || r.lesson_id}: [${r.outcome}] ${r.message}`;
          logList.appendChild(li);
        }
      }

      setStatusBanner(
        `Sincronização concluída: ${result.processed_count} item(ns), ${result.conflict_count} conflito(s) tratado(s).`,
        result.conflict_count > 0 ? "warning" : "success"
      );
      await refreshPendingSyncList();
    } catch (err) {
      setStatusBanner(err.message || "Falha na sincronização.", "error");
    }
  }

  async function refreshPendingSyncList() {
    const list = document.getElementById("offline-pending-list");
    if (!list) return;
    const items = await idbGetAll(STORE_SYNC).catch(() => []);
    list.innerHTML = "";
    if (items.length === 0) {
      const li = document.createElement("li");
      li.className = "muted";
      li.textContent = "Nenhuma alteração pendente na fila local.";
      list.appendChild(li);
      return;
    }
    for (const item of items) {
      const li = document.createElement("li");
      li.textContent = `${item.lesson_title} — estado: ${item.status}, etapa ${item.last_step_order}`;
      list.appendChild(li);
    }
  }

  async function refreshLocalBadges() {
    const packages = await idbGetAll(STORE_PACKAGES).catch(() => []);
    const byId = new Map(packages.map((p) => [p.lesson_id, p]));
    document.querySelectorAll("[data-offline-lesson-card]").forEach((card) => {
      const lessonId = card.dataset.lessonId;
      const expectedVersion = card.dataset.contentVersion;
      const badge = card.querySelector("[data-offline-local-badge]");
      const openBtn = card.querySelector("[data-action='open-offline']");
      const removeBtn = card.querySelector("[data-action='remove-offline']");
      const pkg = byId.get(lessonId);
      if (pkg && badge) {
        badge.textContent =
          pkg.content_version === expectedVersion
            ? "Disponível offline neste navegador"
            : "Disponível offline (versão anterior — recomenda-se atualizar)";
        badge.className = "badge badge-success";
      } else if (badge) {
        badge.textContent = "Não baixada neste navegador";
        badge.className = "badge";
      }
      if (openBtn) openBtn.disabled = !pkg;
      if (removeBtn) removeBtn.disabled = !pkg;
    });
  }

  document.addEventListener("DOMContentLoaded", async () => {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => undefined);
    }

    updateNetworkIndicator();
    window.addEventListener("online", () => {
      updateNetworkIndicator();
      syncPendingProgress().catch(() => undefined);
    });
    window.addEventListener("offline", updateNetworkIndicator);

    document.addEventListener("click", (event) => {
      const btn = event.target.closest("[data-action]");
      if (!btn) return;
      const action = btn.dataset.action;
      const lessonId = btn.dataset.lessonId;
      if (action === "download-offline" && lessonId) {
        downloadLessonPackage(lessonId);
      } else if (action === "open-offline" && lessonId) {
        openOfflineReader(lessonId);
      } else if (action === "remove-offline" && lessonId) {
        removeLessonPackage(lessonId);
      } else if (action === "sync-offline") {
        syncPendingProgress();
      }
    });

    await refreshLocalBadges();
    await refreshPendingSyncList();
  });
})();
