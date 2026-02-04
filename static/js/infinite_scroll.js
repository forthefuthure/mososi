/**
 * Generic Infinite Scroll Implementation
 * Works with any feed that has pagination support
 */

class InfiniteScroll {
    constructor(options) {
        this.containerSelector = options.containerSelector || '#posts-container';
        this.loadingSpinnerSelector = options.loadingSpinnerSelector || '#loading-spinner';
        this.endOfFeedSelector = options.endOfFeedSelector || '#end-of-feed';
        this.ajaxUrl = options.ajaxUrl;
        this.currentPage = options.initialPage || 1;
        this.hasMore = options.hasMore !== undefined ? options.hasMore : true;
        this.isLoading = false;
        this.extraParams = options.extraParams || {};
        this.threshold = options.threshold || 300; // px from bottom to trigger load
        
        this.init();
    }
    
    init() {
        // Bind scroll event
        window.addEventListener('scroll', () => this.onScroll());
        
        // Also listen for manual trigger events
        document.addEventListener('loadMorePosts', () => this.loadMore());
    }
    
    onScroll() {
        const scrollPosition = window.innerHeight + window.scrollY;
        const pageHeight = document.documentElement.scrollHeight;
        
        // Load more when user is near bottom
        if (scrollPosition >= pageHeight - this.threshold) {
            this.loadMore();
        }
    }
    
    loadMore() {
        if (this.isLoading || !this.hasMore) return;
        
        this.isLoading = true;
        this.showLoading();
        
        this.currentPage++;
        
        // Build URL with params
        const url = new URL(this.ajaxUrl, window.location.origin);
        url.searchParams.set('page', this.currentPage);
        
        // Add extra params
        for (const [key, value] of Object.entries(this.extraParams)) {
            url.searchParams.set(key, value);
        }
        
        fetch(url)
            .then(response => response.json())
            .then(data => this.handleResponse(data))
            .catch(error => this.handleError(error));
    }
    
    handleResponse(data) {
        if (data.html) {
            const container = document.querySelector(this.containerSelector);
            container.insertAdjacentHTML('beforeend', data.html);
        }
        
        this.hasMore = data.has_more;
        
        if (!this.hasMore) {
            this.showEndOfFeed();
        }
        
        this.isLoading = false;
        this.hideLoading();
        
        // Dispatch event for listeners
        document.dispatchEvent(new CustomEvent('postsLoaded', { 
            detail: { 
                page: this.currentPage,
                hasMore: this.hasMore 
            }
        }));
    }
    
    handleError(error) {
        console.error('Error loading more posts:', error);
        this.isLoading = false;
        this.hideLoading();
        
        // Show error message
        const container = document.querySelector(this.containerSelector);
        container.insertAdjacentHTML('beforeend', `
            <div class="alert alert-danger" role="alert" style="margin: 20px; border-radius: 12px;">
                <i class="bi bi-exclamation-triangle"></i>
                Failed to load more posts. Please try again.
            </div>
        `);
    }
    
    showLoading() {
        const spinner = document.querySelector(this.loadingSpinnerSelector);
        if (spinner) spinner.classList.add('active');
    }
    
    hideLoading() {
        const spinner = document.querySelector(this.loadingSpinnerSelector);
        if (spinner) spinner.classList.remove('active');
    }
    
    showEndOfFeed() {
        const endOfFeed = document.querySelector(this.endOfFeedSelector);
        if (endOfFeed) endOfFeed.style.display = 'block';
    }
    
    // Public method to reset pagination
    reset() {
        this.currentPage = 1;
        this.hasMore = true;
        this.isLoading = false;
        
        const container = document.querySelector(this.containerSelector);
        if (container) container.innerHTML = '';
        
        const endOfFeed = document.querySelector(this.endOfFeedSelector);
        if (endOfFeed) endOfFeed.style.display = 'none';
    }
    
    // Public method to update extra params (e.g., when changing layers/filters)
    updateParams(newParams) {
        this.extraParams = { ...this.extraParams, ...newParams };
        this.reset();
        this.loadMore();
    }
}

// Export for use in templates
window.InfiniteScroll = InfiniteScroll;
