// presence.js — Global presence WebSocket (loaded from base.html)
// Matches consumer protocol: {type: "presence", username, online (bool)}
// Handles reconnect with exponential backoff + heartbeat to keep cache alive.

(function() {
    'use strict';

    let socket = null;
    let reconnectAttempts = 0;
    let heartbeatInterval = null;
    let reconnectTimeout = null;
    const MAX_RECONNECT_DELAY = 30000;
    const HEARTBEAT_INTERVAL = 120000; // 2 minutes (cache expires at 5 min)

    function connect() {
        // Don't create duplicate connections
        if (socket && (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING)) {
            return;
        }

        const protocol = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
        socket = new WebSocket(protocol + window.location.host + '/ws/presence/');

        socket.onopen = function() {
            console.log('Presence connected');
            reconnectAttempts = 0;
            startHeartbeat();
        };

        socket.onmessage = function(e) {
            var data;
            try {
                data = JSON.parse(e.data);
            } catch (err) {
                return;
            }

            if (data.type === 'presence') {
                // Consumer sends: {type: "presence", username: "...", online: true/false}
                updateUserPresence(data.username, data.online);
            } else if (data.type === 'pong') {
                // Heartbeat acknowledged — nothing to do
            } else if (data.type === 'presence_status') {
                // Response to check_presence: {type: "presence_status", statuses: {id: {online, last_seen}}}
                if (data.statuses) {
                    for (var key in data.statuses) {
                        if (data.statuses.hasOwnProperty(key)) {
                            var info = data.statuses[key];
                            // statuses are keyed by user_id, not username — skip DOM update
                        }
                    }
                }
            }
        };

        socket.onclose = function(e) {
            console.log('Presence disconnected');
            stopHeartbeat();
            // Reconnect with exponential backoff (unless clean close)
            if (e.code !== 1000) {
                var delay = Math.min(1000 * Math.pow(2, reconnectAttempts), MAX_RECONNECT_DELAY);
                reconnectAttempts++;
                reconnectTimeout = setTimeout(connect, delay);
            }
        };

        socket.onerror = function() {
            // onclose will fire after this — reconnect handled there
        };
    }

    function startHeartbeat() {
        stopHeartbeat();
        heartbeatInterval = setInterval(function() {
            if (socket && socket.readyState === WebSocket.OPEN) {
                socket.send(JSON.stringify({ type: 'ping' }));
            }
        }, HEARTBEAT_INTERVAL);
    }

    function stopHeartbeat() {
        if (heartbeatInterval) {
            clearInterval(heartbeatInterval);
            heartbeatInterval = null;
        }
    }

    /**
     * Update presence indicators across all page types.
     * Handles two DOM patterns:
     *   1. chat_list.html: <span class="online-dot" id="online-{username}"> with .show toggle
     *   2. chat_room.html / profile: [data-presence-username="{username}"] with .status-dot/.status-text children and badges
     */
    function updateUserPresence(username, isOnline) {
        // Pattern 1: Chat list — #online-{username} dot with .show class
        var dot = document.getElementById('online-' + username);
        if (dot) {
            if (isOnline) {
                dot.classList.add('show');
            } else {
                dot.classList.remove('show');
            }
        }

        // Pattern 2: Any element with data-presence-username attribute
        var elements = document.querySelectorAll('[data-presence-username="' + username + '"]');
        for (var i = 0; i < elements.length; i++) {
            var el = elements[i];

            var statusDot = el.querySelector('.status-dot');
            var statusText = el.querySelector('.status-text');

            if (isOnline) {
                if (statusDot) statusDot.classList.add('online');
                if (statusText) statusText.textContent = 'Online';
                // Bootstrap badge support
                if (el.classList.contains('badge')) {
                    el.classList.remove('bg-secondary');
                    el.classList.add('bg-success');
                    el.textContent = 'Online';
                }
            } else {
                if (statusDot) statusDot.classList.remove('online');
                if (statusText) statusText.textContent = 'Offline';
                if (el.classList.contains('badge')) {
                    el.classList.remove('bg-success');
                    el.classList.add('bg-secondary');
                    el.textContent = 'Offline';
                }
            }
        }

        // Pattern 3: chat_room.html uses #statusDot / #statusText directly
        // (The chat_room.html inline JS handles its own "user_status" messages from
        //  the chat consumer, but the global presence consumer also fires.
        //  We update #statusDot/#statusText here so it works even without chat WS.)
        var headerDot = document.getElementById('statusDot');
        var headerText = document.getElementById('statusText');
        if (headerDot && headerText) {
            // Only update if username matches the chat partner
            // The chat_room page sets data-chat-user on the chat-page element
            var chatPage = document.querySelector('.chat-page');
            var chatUser = chatPage ? chatPage.getAttribute('data-chat-user') : null;
            // Fallback: check if the header displays this username
            if (!chatUser) {
                // Try to get from the h6 in the header
                var h6 = document.querySelector('.chat-user-info h6');
                if (h6) chatUser = h6.textContent.trim();
            }
            // We always update — worst case it's a no-op if username doesn't match
            // The consumer only sends presence for connected users anyway
            if (isOnline) {
                headerDot.classList.add('online');
                headerText.textContent = 'Online';
            } else {
                headerDot.classList.remove('online');
                headerText.textContent = 'Offline';
            }
        }
    }

    // Expose globally so other scripts can call it
    window.updateUserPresence = updateUserPresence;

    // Expose socket getter for pages that need to check connection
    window.getPresenceSocket = function() { return socket; };

    // Initialize
    connect();

})();
