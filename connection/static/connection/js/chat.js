document.addEventListener('DOMContentLoaded', function() {
  const form = document.getElementById('sendForm');
  const input = document.getElementById('messageInput');
  const chatBox = document.getElementById('chat-box');
  const receiverId = document.getElementById('receiver_id').value;
  const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;

  form.addEventListener('submit', function(e) {
    e.preventDefault();
    const content = input.value.trim();
    if (!content) return;

    fetch('/connection/send-message/', {
      method: 'POST',
      headers: {
        'X-CSRFToken': csrfToken,
        'Content-Type': 'application/x-www-form-urlencoded'
      },
      body: `receiver_id=${receiverId}&content=${encodeURIComponent(content)}`
    })
    .then(res => res.json())
    .then(data => {
      if (data.status === 'sent') {
        const div = document.createElement('div');
        div.classList.add('message', 'sent');
        div.innerHTML = `<strong>${data.sender}:</strong> ${data.content} <span class="time">${data.timestamp}</span>`;
        chatBox.appendChild(div);
        chatBox.scrollTop = chatBox.scrollHeight;
        input.value = '';
      }
    });
  });

  // Auto refresh messages every few seconds (basic real-time simulation)
  setInterval(() => {
    fetch(window.location.href)
      .then(res => res.text())
      .then(html => {
        const parser = new DOMParser();
        const doc = parser.parseFromString(html, 'text/html');
        const newBox = doc.querySelector('#chat-box').innerHTML;
        chatBox.innerHTML = newBox;
      });
  }, 5000);
});
