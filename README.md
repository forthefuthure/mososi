# Mososi - Next Gen Social Platform

**Mososi** is a modular, multi-dimensional social networking platform designed to cater to the diverse needs of modern users. Unlike traditional monolithic feeds, Mososi splits the user experience into five distinct, purpose-driven modules, ensuring that content is consumed in the right context.

---

## 🚀 Platform Architecture

Mososi is built on a **Modular MVC Architecture** using Django (Python). The system is decoupled into specific apps for scalability and maintainability.

### 📱 Core Feed Modules
1.  **Social Feed (`normal_feed`)**
    *   *Purpose:* General social interaction, life updates, and friends.
    *   *Algorithm:* Layered Feed (Fresh, Active, Evergreen).
    *   *Features:* Nested comments, Likes, Shares.
2.  **Business Network (`business_feed`)**
    *   *Purpose:* Professional networking, hiring, and partnerships.
    *   *Features:* Opportunity Marking (Hiring, Investing), Collaboration Requests, Saved Opportunities Dashboard.
3.  **Knowledge Hub (`learn_feed`)**
    *   *Purpose:* Q&A and educational content sharing.
    *   *Features:* Question/Answer structure, "Solved" status, Upvoting logic.
4.  **Entertainment (`entertainment_feed`)**
    *   *Purpose:* High-density media consumption (Shorts/Reels style).
    *   *Features:* Immersive vertical grid, Trending algorithms.
5.  **Mososi Live (`live_feed`)**
    *   *Purpose:* Real-time broadcasting and collaboration.
    *   *Features:* Multi-camera support, Live Chat, Pulse indicators.

### ⚙️ Shared Services
*   **Interactions (`apps/interactions`)**: unified system for `@Mentions` and `#Hashtags` across all feeds.
*   **Notifications (`apps/notifications`)**: Real-time alert system via WebSockets.
*   **Search & Discovery (`apps/search_app`)**: Centralized search engine with logging and trending analysis.
*   **Connection**: Friendships and user relationships.

---

## 📱 Mobile App API

Mososi provides a high-performance REST API under `/api/v1/` built with **Django REST Framework** and **SimpleJWT**. This backend is ready to power a **Flutter** or **React Native** application.

### Authentication (JWT)
Mobile apps should use the following endpoints for secure access:
- `POST /api/v1/token/`: Login with `username` and `password` to receive `access` and `refresh` tokens.
- `POST /api/v1/token/refresh/`: Refresh an expired access token.
- `POST /api/v1/register/`: Create a new account via API.

### Core Endpoints
- **Social Feed:** `GET/POST /api/v1/social/`
- **Business Opportunities:** `GET /api/v1/business/`
- **Knowledge Hub:** `GET /api/v1/learn/`
- **Discovery (Search):** `GET /api/v1/explore/?q=keyword`
- **User Profiles:** `GET /api/v1/profile/`

*Note: All API requests (except login/register) must include the `Authorization: Bearer <token>` header.*

---

## 🛠️ Tech Stack & Requirements

*   **Backend:** Python 3.10+, Django 5.x
*   **Real-time:** Django Channels, Redis (via `channels_redis`)
*   **Frontend:** HTML5, Bootstrap 5, HTMX, Vanilla JS (ES6+)
*   **Database:** SQLite (Dev), PostgreSQL (Recommended for Prod)

---

## ⚡ Quick Start Guide

### 1. Installation
```bash
# Clone the repository
git clone <repo_url>
cd socialnet

# Create Virtual Environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install Dependencies
pip install -r requirements.txt
```

### 2. Configuration
*   Ensure Redis is running (`redis-server`).
*   Update `settings.py` if using a custom database.

### 3. Database Setup
```bash
# Apply migrations for all modules
python manage.py makemigrations
python manage.py migrate
```

### 4. Run the Server
For full real-time functionality (WebSockets), use Daphne:
```bash
daphne -p 8000 socialnet.asgi:application
```
*Access the site at `http://127.0.0.1:8000`*

### 5. Create Test Data (Optional)
Populate the database with dummy users, posts, and live sessions:
```bash
python manage.py populate_data
```

---

## 👔 Manager's Guide

### Admin Panel
Access `http://127.0.0.1:8000/admin` to manage the platform.
*   **Users:** Manage accounts and permissions.
*   **Feeds:** Moderate content across all 5 modules independently.
*   **Search Logs:** View what users are searching for to identify trends.
*   **Reports:** (Future) Handle flagged content.

### Content Strategy
*   **Business Feed:** Use "Pinned" or "Featured" flags (admin-side) to highlight premium opportunities.
*   **Live Feed:** Monitor active sessions and feature high-quality streams.

---

## 👨‍💻 Developer's Guide

### Adding a New Feed
1.  Create a new app: `python manage.py startapp <name>_feed`.
2.  Inherit from `base.html` and include `includes/feed_nav.html`.
3.  Register in `settings.py` and `urls.py`.
4.  Implement `InteractionService.process_content()` in your create views to enable tagging/mentions.

### Code Style
*   **Templates:** Use `theme.css` classes (`card`, `rounded-4`, `shadow-sm`) for consistency.
*   **JS:** Avoid inline scripts. Use modular JS files in `static/js/`.
*   **Real-time:** Use `NotificationService.create_notification()` for any user-to-user action.

---

## 🔒 Security Note
*   **Secret Keys:** Never commit `SECRET_KEY` or email credentials. Use `.env` files.
*   **Debug Mode:** Set `DEBUG = False` in production.
*   **Static Files:** Configure Nginx/Apache to serve static files in production.

---

**Built with ❤️ for the Mososi Community.**