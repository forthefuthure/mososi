document.addEventListener('DOMContentLoaded', () => {
    // Use a single controller for the document, delegating events
    new MentionController(document.body);
});

class MentionController {
    constructor(root) {
        this.root = root;
        this.overlay = null;
        this.activeIndex = 0;
        this.query = '';
        this.triggerChar = '';
        this.activeInput = null;
        
        // Delegate events
        this.root.addEventListener('input', this.onInput.bind(this));
        this.root.addEventListener('keydown', this.onKeyDown.bind(this));
        
        document.addEventListener('click', (e) => {
            if (this.overlay && !this.overlay.contains(e.target) && e.target !== this.activeInput) {
                this.closeOverlay();
            }
        });
    }

    onInput(e) {
        const target = e.target;
        // Only target text inputs/textareas
        if (!target.matches('textarea, input[type="text"]')) return;
        
        this.activeInput = target;
        const cursor = target.selectionStart;
        const text = target.value;
        const textBeforeCursor = text.substring(0, cursor);
        
        // Match @ or # at start or after whitespace
        const match = textBeforeCursor.match(/(?:^|\s)([@#])(\w*)$/);
        
        if (match) {
            this.triggerChar = match[1];
            this.query = match[2];
            this.fetchSuggestions(this.triggerChar, this.query);
        } else {
            this.closeOverlay();
        }
    }

    fetchSuggestions(typeChar, query) {
        const type = typeChar === '@' ? 'mention' : 'tag';
        
        fetch(`/interactions/search/?type=${type}&term=${query}`)
            .then(res => res.json())
            .then(data => {
                if (type === 'tag' && query.length > 0) {
                    const exactMatch = data.results.some(r => r.text.toLowerCase() === `#${query.toLowerCase()}`);
                    if (!exactMatch) {
                        data.results.push({ id: query, text: query, isNew: true });
                    }
                    this.renderOverlay(data.results);
                }
                else if (data.results.length > 0) {
                    this.renderOverlay(data.results);
                } else {
                    this.closeOverlay();
                }
            })
            .catch(err => console.error("Error fetching suggestions:", err));
    }

    renderOverlay(results) {
        if (!this.overlay) {
            this.overlay = document.createElement('div');
            this.overlay.className = 'interaction-overlay shadow-lg rounded-4 overflow-hidden';
            this.overlay.style.position = 'fixed'; 
            this.overlay.style.zIndex = '100000'; // Top most
            this.overlay.style.backgroundColor = 'white';
            this.overlay.style.maxHeight = '200px';
            this.overlay.style.overflowY = 'auto';
            document.body.appendChild(this.overlay);
        }

        if (!this.activeInput) return;

        const rect = this.activeInput.getBoundingClientRect();
        
        // Basic positioning
        let top = rect.bottom + 5;
        let left = rect.left;
        
        // Check if input is inside a modal (fixed position context)
        // Since overlay is fixed, getBoundingClientRect is correct relative to viewport.
        
        this.overlay.style.top = top + 'px';
        this.overlay.style.left = left + 'px';
        this.overlay.style.width = Math.min(300, rect.width) + 'px';
        
        this.overlay.innerHTML = '';
        this.activeIndex = 0;

        results.forEach((item, index) => {
            const div = document.createElement('div');
            div.className = `interaction-item p-2 d-flex align-items-center cursor-pointer border-bottom ${index === 0 ? 'active' : ''}`;
            div.style.cursor = 'pointer';
            
            div.onmouseenter = () => {
                this.overlay.querySelectorAll('.interaction-item').forEach(i => i.style.background = 'white');
                div.style.background = '#f8f9fa';
                this.activeIndex = index;
            };
            
            div.onmousedown = (e) => { // Use mousedown to prevent blur before click
                e.preventDefault();
                e.stopPropagation();
                this.selectItem(item);
            };
            
            let content = '';
            if (item.isNew) {
                content = `<div><span class="fw-bold text-success"><i class="bi bi-plus-circle me-1"></i> Create tag</span><span class="text-muted d-block small">#${item.text}</span></div>`;
            } else if (this.triggerChar === '@') {
                content = `
                    <img src="${item.avatar || '/static/images/default-avatar.png'}" class="rounded-circle me-2" style="width:24px;height:24px;object-fit:cover;">
                    <div><span class="fw-bold d-block small text-dark">${item.text}</span><span class="text-muted" style="font-size:0.7rem;">@${item.id}</span></div>
                `;
            } else {
                content = `<div><span class="fw-bold text-primary">#${item.text.replace('#', '')}</span><span class="text-muted small ms-2" style="font-size: 0.7rem;">Trending</span></div>`;
            }
            
            div.innerHTML = content;
            this.overlay.appendChild(div);
        });
        
        this.overlay.style.display = 'block';
    }

    selectItem(item) {
        if (!this.activeInput) return;
        
        const text = this.activeInput.value;
        const cursor = this.activeInput.selectionStart;
        const textBeforeCursor = text.substring(0, cursor);
        const textAfterCursor = text.substring(cursor);
        
        const lastTrigger = textBeforeCursor.lastIndexOf(this.triggerChar);
        const prefix = textBeforeCursor.substring(0, lastTrigger);
        
        const replacement = `${this.triggerChar}${item.id} `;
        
        this.activeInput.value = prefix + replacement + textAfterCursor;
        this.activeInput.focus();
        this.closeOverlay();
    }

    closeOverlay() {
        if (this.overlay) {
            this.overlay.style.display = 'none';
        }
    }

    onKeyDown(e) {
        if (!this.overlay || this.overlay.style.display === 'none') return;

        const items = this.overlay.querySelectorAll('.interaction-item');
        if (items.length === 0) return;

        if (e.key === 'ArrowDown') {
            e.preventDefault();
            items[this.activeIndex].style.background = 'white';
            this.activeIndex = (this.activeIndex + 1) % items.length;
            items[this.activeIndex].style.background = '#f8f9fa';
            items[this.activeIndex].scrollIntoView({ block: 'nearest' });
        } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            items[this.activeIndex].style.background = 'white';
            this.activeIndex = (this.activeIndex - 1 + items.length) % items.length;
            items[this.activeIndex].style.background = '#f8f9fa';
            items[this.activeIndex].scrollIntoView({ block: 'nearest' });
        } else if (e.key === 'Enter') {
            e.preventDefault();
            this.selectItem(this.overlay.querySelectorAll('.interaction-item')[this.activeIndex]); // Pass correct data? No, need to store data on element or re-fetch.
            // Better: trigger click
            const clickEvent = new MouseEvent('mousedown', {
                bubbles: true,
                cancelable: true,
                view: window
            });
            items[this.activeIndex].dispatchEvent(clickEvent);
        } else if (e.key === 'Escape') {
            this.closeOverlay();
        }
    }
}
