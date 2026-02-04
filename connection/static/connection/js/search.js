document.addEventListener('DOMContentLoaded', function() {
  document.querySelectorAll('.send-link').forEach(button => {
    button.addEventListener('click', function() {
      const userId = this.getAttribute('data-id');
      fetch(`/connection/link/send/${userId}/`, {

        method: 'POST',
        headers: {
          'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value,
          'Content-Type': 'application/x-www-form-urlencoded'
        },
        body: `receiver_id=${userId}`
      })
      .then(res => res.json())
      .then(data => {
        if (data.status === 'sent') {
          this.textContent = 'Request Sent';
          this.disabled = true;
        } else if (data.status === 'exists') {
          this.textContent = 'Already Linked';
          this.disabled = true;
        }
      });
    });
  });
});
