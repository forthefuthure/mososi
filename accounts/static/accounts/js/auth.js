// Small enhancements for auth (login/register) pages

document.addEventListener('DOMContentLoaded', () => {
  // Toggle password visibility if toggle buttons exist
  document.querySelectorAll('[data-toggle-password]').forEach(btn => {
    btn.addEventListener('click', () => {
      const targetId = btn.getAttribute('data-toggle-password');
      const input = document.getElementById(targetId);
      if (!input) return;
      const isPassword = input.type === 'password';
      input.type = isPassword ? 'text' : 'password';
      btn.innerHTML = isPassword ? '<i class="bi bi-eye-slash"></i>' : '<i class="bi bi-eye"></i>';
    });
  });

  // Real-time username availability checking - ONLY on registration pages
  const usernameInput = document.getElementById('id_username');
  // Only run if we're on a registration page (check for password confirmation field or registration form)
  const isRegistrationPage = document.getElementById('id_password2') || 
                             document.querySelector('form[action*="register"]') ||
                             window.location.pathname.includes('/register');
  
  if (usernameInput && isRegistrationPage) {
    let debounceTimer;
    const usernameGroup = usernameInput.closest('.auth-form-group');
    let statusElement = usernameGroup.querySelector('.username-status');
    
    // Create status element if it doesn't exist
    if (!statusElement) {
      statusElement = document.createElement('div');
      statusElement.className = 'username-status';
      usernameGroup.appendChild(statusElement);
    }

    usernameInput.addEventListener('input', (e) => {
      const username = e.target.value.trim();
      
      // Clear previous timer
      clearTimeout(debounceTimer);
      
      // Clear status if empty
      if (!username) {
        statusElement.innerHTML = '';
        statusElement.className = 'username-status';
        usernameInput.classList.remove('username-available', 'username-taken', 'username-invalid');
        return;
      }

      // Show loading state
      statusElement.innerHTML = '<i class="bi bi-hourglass-split"></i> Checking...';
      statusElement.className = 'username-status username-checking';
      usernameInput.classList.remove('username-available', 'username-taken', 'username-invalid');

      // Debounce: wait 500ms after user stops typing
      debounceTimer = setTimeout(() => {
        checkUsernameAvailability(username);
      }, 500);
    });

    function checkUsernameAvailability(username) {
      const url = `/accounts/check-username/?username=${encodeURIComponent(username)}`;
      
      fetch(url)
        .then(response => response.json())
        .then(data => {
          if (data.available) {
            // Username is available
            statusElement.innerHTML = `<i class="bi bi-check-circle"></i> ${data.message}`;
            statusElement.className = 'username-status username-available';
            usernameInput.classList.add('username-available');
            usernameInput.classList.remove('username-taken', 'username-invalid');
          } else {
            // Username is not available or invalid
            statusElement.innerHTML = `<i class="bi bi-x-circle"></i> ${data.message}`;
            statusElement.className = 'username-status username-error';
            if (data.valid) {
              usernameInput.classList.add('username-taken');
            } else {
              usernameInput.classList.add('username-invalid');
            }
            usernameInput.classList.remove('username-available');
          }
        })
        .catch(error => {
          console.error('Error checking username:', error);
          statusElement.innerHTML = '<i class="bi bi-exclamation-triangle"></i> Error checking availability';
          statusElement.className = 'username-status username-error';
        });
    }
  }
});


