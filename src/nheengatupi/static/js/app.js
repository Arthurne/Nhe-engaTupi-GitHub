/* Comportamentos progressivos da interface sem scripts inline. */

function getCookie(name) {
  const prefix = `${name}=`;
  const parts = document.cookie.split(";");
  for (const part of parts) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      return decodeURIComponent(trimmed.slice(prefix.length));
    }
  }
  return null;
}

document.addEventListener("htmx:configRequest", (event) => {
  const csrfToken = getCookie("nheengatupi_csrf");
  if (csrfToken) {
    event.detail.headers["X-CSRF-Token"] = csrfToken;
  }
});

document.addEventListener("DOMContentLoaded", () => {
  const players = document.querySelectorAll("[data-audio-player]");
  players.forEach((audioEl) => {
    const showPlaybackError = () => {
      const container = audioEl.closest(".audio-box");
      const errorBox = container ? container.querySelector(".audio-error-msg") : null;
      if (errorBox) {
        errorBox.textContent =
          "Não foi possível reproduzir o áudio no momento. Utilize a grafia escrita acima.";
        errorBox.hidden = false;
      }
    };

    audioEl.addEventListener("error", showPlaybackError);
    audioEl.querySelectorAll("source").forEach((sourceEl) => {
      sourceEl.addEventListener("error", showPlaybackError);
    });
  });

  document.querySelectorAll("[data-clear-offline-on-submit='true']").forEach((formEl) => {
    formEl.addEventListener("submit", () => {
      if ("indexedDB" in window) {
        window.indexedDB.deleteDatabase("nheengatupi_offline_db");
      }
      if ("caches" in window) {
        window.caches.delete("nheengatupi-audio-v1").catch(() => undefined);
      }
    });
  });
});
