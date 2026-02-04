// presence.js — handles online/offline status updates

document.addEventListener("DOMContentLoaded", () => {
  const protocol = window.location.protocol === "https:" ? "wss://" : "ws://";
  const presenceSocket = new WebSocket(protocol + window.location.host + "/ws/presence/");

  presenceSocket.onmessage = function (e) {
    const data = JSON.parse(e.data);

    if (data.type === "user_status") {
      const { username, status } = data;
      const badge = document.querySelector(`.user-status-badge[data-username='${username}']`);

      if (badge) {
        badge.textContent = status === "online" ? "Online" : "Offline";
        badge.classList.toggle("bg-success", status === "online");
        badge.classList.toggle("bg-secondary", status === "offline");
      }
    }
  };

  presenceSocket.onopen = () => console.log("✅ Presence socket connected");
  presenceSocket.onclose = () => console.warn("⚠️ Presence socket disconnected");
});
