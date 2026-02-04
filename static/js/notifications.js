console.log("🔔 notifications.js loaded");

document.addEventListener('DOMContentLoaded', () => {
    // 1. Initialize Bootstrap Dropdowns explicitly
    const dropdownElementList = [].slice.call(document.querySelectorAll('.dropdown-toggle'));
    dropdownElementList.map(function (dropdownToggleEl) {
        return new bootstrap.Dropdown(dropdownToggleEl);
    });

    // 2. WebSocket Connection
    const protocol = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
    const notifSocket = new WebSocket(protocol + window.location.host + '/ws/notifications/');

    notifSocket.onopen = () => console.log("✅ Notification socket connected");
    
    notifSocket.onmessage = function(e) {
        const data = JSON.parse(e.data);
        console.log("📩 Notification received:", data);

        // A. Chat List Updates
        if (data.type === 'chat_list_update') {
            handleChatUpdate(data);
        }

        // B. System Notifications
        if (data.type === 'notification') {
            handleSystemNotification(data);
        }
        
        // C. Unread Count (Global)
        if (data.type === 'unread_count_update') {
             updateGlobalBadge(data.count);
        }
    };

    notifSocket.onclose = () => console.warn("⚠️ Notification socket closed");

    // 3. Fetch Initial State
    fetchInitialNotifications();
});

function fetchInitialNotifications() {
    fetch('/notifications/api/get/')
    .then(res => res.json())
    .then(data => {
        updateGlobalNotifBadge(data.unread_count);
        
        const list = document.getElementById('notif-items');
        const noNotifs = document.getElementById('no-notifs');
        
        if (data.notifications.length > 0 && list) {
            if (noNotifs) noNotifs.style.display = 'none';
            // Clear placeholder list if any except 'no-notifs'
            // For now just append
            
            data.notifications.forEach(n => {
                const notifHtml = buildNotifHtml(n);
                list.insertAdjacentHTML('beforeend', notifHtml);
            });
        }
    });
}

function handleChatUpdate(data) {
    const listContainer = document.getElementById('messagesList');
    if (listContainer) {
        const existingRow = document.getElementById(`chat-row-${data.username}`);
        if (existingRow) existingRow.remove();

        const isUnread = data.user_unread_count > 0;
        const badgeHtml = isUnread ? `<span class="msg-badge">${data.user_unread_count}</span>` : '';
        const previewClass = isUnread ? 'unread' : '';
        const profileUrl = `/connection/chat/${data.username}/`; 
        const deleteUrl = `/connection/messages/delete/${data.sender_id}/`;

        const newHtml = `
        <div class="message-item fade-in" id="chat-row-${data.username}" onclick="window.location.href='${profileUrl}'">
            <img src="${data.profile_picture}" class="msg-avatar" alt="${data.username}">
            <div class="msg-content">
                <div class="msg-name">${data.full_name}</div>
                <p class="msg-preview ${previewClass}">${data.last_message}</p>
            </div>
            <div class="msg-meta">
                <span class="msg-time">${data.timestamp}</span>
                ${badgeHtml}
            </div>
            <div class="msg-actions" onclick="event.stopPropagation();">
                <a href="${deleteUrl}" class="btn-delete" onclick="return confirm('Delete this conversation?');">
                    <i class="bi bi-trash"></i>
                </a>
            </div>
        </div>`;
        listContainer.insertAdjacentHTML('afterbegin', newHtml);
    }
    
    updateGlobalBadge(data.total_unread_count);
}

function handleSystemNotification(data) {

    updateGlobalNotifBadge(data.unread_count);



    const list = document.getElementById('notif-items');

    const noNotifs = document.getElementById('no-notifs');

    if (list) {

        if (noNotifs) noNotifs.style.display = 'none';

        const notifHtml = buildNotifHtml(data);

        list.insertAdjacentHTML('afterbegin', notifHtml);

    }

}



function buildNotifHtml(data) {

    // Escape quotes for onclick

    const url = data.url;

    return `

    <a href="${url}" onclick="markAsRead(event, this, ${data.id}, '${url}')" class="dropdown-item d-flex align-items-center p-3 border-bottom gap-3 notification-item" style="white-space: normal; background-color: ${data.is_read ? '#fff' : '#f0f2f5'};"><img src="${data.sender_avatar}" class="rounded-circle" style="width: 40px; height: 40px; object-fit: cover;"><div><p class="mb-0 small"><span class="fw-bold text-dark">${data.sender}</span> ${data.text}</p><small class="text-muted" style="font-size: 0.7rem;">${data.timestamp}</small></div>${!data.is_read ? '<span class="d-inline-block bg-primary rounded-circle p-1 ms-auto unread-dot" style="width: 8px; height: 8px;"></span>' : ''}</a>`;

}



function markAsRead(e, el, notifId, url) {

    e.preventDefault(); // Pause nav

    

    // Optimistic UI update

    el.style.backgroundColor = '#fff';

    const dot = el.querySelector('.unread-dot');

    if (dot) dot.remove();

    

    // Decrement badge

    const badge = document.getElementById('globalNotifBadge');

    if (badge && badge.textContent > 0) {

        let count = parseInt(badge.textContent) - 1;

        badge.textContent = count;

        if (count <= 0) badge.style.display = 'none';

    }



    // Backend call

    fetch(`/notifications/api/read/${notifId}/`, {

        method: 'POST',

        headers: {

            'X-CSRFToken': getCookie('csrftoken')

        }

    }).then(() => {

        window.location.href = url; // Resume nav

    });

}



// Helper to get CSRF token

function getCookie(name) {

    let cookieValue = null;

    if (document.cookie && document.cookie !== '') {

        const cookies = document.cookie.split(';');

        for (let i = 0; i < cookies.length; i++) {

            const cookie = cookies[i].trim();

            if (cookie.substring(0, name.length + 1) === (name + '=')) {

                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));

                break;

            }

        }

    }

    return cookieValue;

}



function updateGlobalBadge(count) {
    // For Chat Messages (Bottom Nav)
    const navBadge = document.querySelector('.bottom-nav .nav-badge');
    if (navBadge) {
        navBadge.textContent = count;
        navBadge.style.display = count > 0 ? 'flex' : 'none';
    }
}

function updateGlobalNotifBadge(count) {
    // For System Notifications (Header Bell)
    const badge = document.getElementById('globalNotifBadge');
    if (badge) {
        badge.textContent = count;
        badge.style.display = count > 0 ? 'block' : 'none';
    }
}
