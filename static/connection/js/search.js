document.addEventListener('DOMContentLoaded', function() {
  document.querySelectorAll('.send-link').forEach(button => {
    button.addEventListener('click', function() {
      const userId = this.dataset.id;
      this.disabled = true;
      this.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Linking...';

      fetch("{% url 'connection:send_link_request' %}", {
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
          this.innerHTML = '<i class="bi bi-check-circle"></i> Request Sent';
        } else if (data.status === 'exists') {
          this.innerHTML = '<i class="bi bi-link-45deg"></i> Already Linked';
        } else {
          this.innerHTML = '<i class="bi bi-exclamation-circle"></i> Error';
        }
      })
      .catch(() => {
        this.innerHTML = '<i class="bi bi-exclamation-circle"></i> Failed';
      });
    });
  });
});
