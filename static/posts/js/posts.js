document.addEventListener('DOMContentLoaded', function() {
    document.querySelectorAll('.add-comment-form').forEach(form => {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            const postId = this.getAttribute('data-post-id');
            const input = this.querySelector('.comment-input');
            const content = input.value.trim();
            if (!content) return;

            const csrfToken = this.querySelector('[name=csrfmiddlewaretoken]').value;

            fetch(`/thoughts/add/${postId}/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrfToken,
                    'Content-Type': 'application/x-www-form-urlencoded'
                },
                body: `content=${encodeURIComponent(content)}`
            })
            .then(res => res.json())
            .then(data => {
                if (data.status === 'ok') {
                    // Update latest comment preview
                    const preview = document.getElementById(`latest-comment-${postId}`);
                    preview.innerHTML = `<strong>${data.user}:</strong> ${data.content}`;

                    // Clear input
                    input.value = '';
                } else {
                    alert('Error posting comment.');
                }
            });
        });
    });
});
