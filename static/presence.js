// presence.js
const protocol = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
const presenceSocket = new WebSocket(protocol + window.location.host + '/ws/presence/');

presenceSocket.onopen = () => {
  console.log("Presence connected");
};

presenceSocket.onmessage = e => {
  const data = JSON.parse(e.data);

  if (data.type === "current_online_list") {
    data.users.forEach(username => updateUserStatus(username, "online"));
  } 
  else if (data.type === "user_status") {
    updateUserStatus(data.username, data.status);
  }
};

function updateUserStatus(username, status) {
  // 1. Handle Chat Header / Profile Badges
  // Look for any element with data-presence-username="username"
  const elements = document.querySelectorAll(`[data-presence-username="${username}"]`);
  
  elements.forEach(el => {
    // If it has a status dot child
    const dot = el.querySelector('.status-dot');
    const text = el.querySelector('.status-text');

    if (status === "online") {
        if (dot) dot.classList.add('online');
        if (text) text.textContent = "Online";
        // Also support bootstrap badges directly
        if (el.classList.contains('badge')) {
            el.classList.replace('bg-secondary', 'bg-success');
            el.textContent = "Online";
        }
    } else {
        if (dot) dot.classList.remove('online');
        if (text) text.textContent = "Offline";
        if (el.classList.contains('badge')) {
            el.classList.replace('bg-success', 'bg-secondary');
            el.textContent = "Offline";
        }
    }
  });
}

presenceSocket.onclose = () => {
  console.log("Presence disconnected");
};