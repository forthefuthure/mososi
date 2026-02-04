// presence.js
console.log("✅ presence.js loaded");

const presenceSocket = new WebSocket(
  'ws://' + window.location.host + '/ws/presence/'
);

presenceSocket.onopen = () => {
  console.log("Presence socket connected");
};

presenceSocket.onmessage = e => {
  const data = JSON.parse(e.data);
  console.log("Presence update:", data);

  if (data.type === "user_status") {
    const badge = document.querySelector(`.user-status-badge[data-username="${data.username}"]`);
    if (badge) {
      badge.textContent = data.status === "online" ? "Online" : "Offline";
      badge.classList.toggle("bg-success", data.status === "online");
      badge.classList.toggle("bg-secondary", data.status !== "online");
    }
  }
};

presenceSocket.onclose = () => {
  console.warn("Presence socket closed");
};
