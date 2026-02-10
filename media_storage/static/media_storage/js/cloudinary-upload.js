/**
 * Cloudinary Direct Upload Module
 * 
 * Handles direct uploads from browser to Cloudinary:
 * 1. Gets signed upload params from server
 * 2. Uploads directly to Cloudinary (bypasses your server)
 * 3. Sends metadata back to server to save in database
 * 
 * Usage:
 *   CloudinaryUpload.upload(file, 'profile_picture', {
 *     onProgress: (percent) => console.log(percent),
 *     onSuccess: (media) => console.log(media.url),
 *     onError: (error) => console.error(error)
 *   });
 */

const CloudinaryUpload = (function() {
    'use strict';

    // Get CSRF token from cookie
    function getCSRFToken() {
        const cookie = document.cookie.split(';').find(c => c.trim().startsWith('csrftoken='));
        return cookie ? cookie.split('=')[1] : '';
    }

    /**
     * Get upload signature from server
     */
    async function getUploadSignature(purpose, extraParams = {}) {
        const params = new URLSearchParams({ purpose, ...extraParams });
        const response = await fetch(`/media/upload/signature/?${params}`, {
            headers: {
                'X-CSRFToken': getCSRFToken(),
            }
        });
        
        if (!response.ok) {
            throw new Error('Failed to get upload signature');
        }
        
        return response.json();
    }

    /**
     * Upload file directly to Cloudinary
     * Supports both signed uploads (with signature) and unsigned uploads (with preset)
     */
    async function uploadToCloudinary(file, params, onProgress) {
        return new Promise((resolve, reject) => {
            const formData = new FormData();
            formData.append('file', file);
            
            // Check if we have an upload preset (unsigned upload) or signature (signed upload)
            if (params.upload_preset) {
                // Unsigned upload with preset
                formData.append('upload_preset', params.upload_preset);
            } else {
                // Signed upload
                formData.append('api_key', params.api_key);
                formData.append('timestamp', params.timestamp);
                formData.append('signature', params.signature);
            }
            
            if (params.folder) formData.append('folder', params.folder);
            if (params.tags) formData.append('tags', params.tags);
            if (params.eager) formData.append('eager', params.eager);
            
            const xhr = new XMLHttpRequest();
            
            xhr.upload.addEventListener('progress', (e) => {
                if (e.lengthComputable && onProgress) {
                    const percent = Math.round((e.loaded / e.total) * 100);
                    onProgress(percent);
                }
            });
            
            xhr.addEventListener('load', () => {
                if (xhr.status >= 200 && xhr.status < 300) {
                    try {
                        const result = JSON.parse(xhr.responseText);
                        resolve(result);
                    } catch (e) {
                        reject(new Error('Invalid response from Cloudinary'));
                    }
                } else {
                    try {
                        const error = JSON.parse(xhr.responseText);
                        reject(new Error(error.error?.message || 'Upload failed'));
                    } catch (e) {
                        reject(new Error('Upload failed'));
                    }
                }
            });
            
            xhr.addEventListener('error', () => {
                reject(new Error('Network error during upload'));
            });
            
            xhr.open('POST', params.upload_url);
            xhr.send(formData);
        });
    }

    /**
     * Save upload metadata to our server
     */
    async function saveMetadata(cloudinaryResponse, purpose) {
        const response = await fetch('/media/upload/save/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCSRFToken(),
            },
            body: JSON.stringify({
                public_id: cloudinaryResponse.public_id,
                secure_url: cloudinaryResponse.secure_url,
                resource_type: cloudinaryResponse.resource_type,
                format: cloudinaryResponse.format,
                width: cloudinaryResponse.width,
                height: cloudinaryResponse.height,
                bytes: cloudinaryResponse.bytes,
                duration: cloudinaryResponse.duration,
                folder: cloudinaryResponse.folder,
                tags: cloudinaryResponse.tags || [],
                version: cloudinaryResponse.version,
                etag: cloudinaryResponse.etag,
                purpose: purpose,
            })
        });
        
        if (!response.ok) {
            throw new Error('Failed to save upload metadata');
        }
        
        return response.json();
    }

    /**
     * Main upload function
     * 
     * @param {File} file - The file to upload
     * @param {string} purpose - Upload purpose (profile_picture, cover_photo, post_image, etc.)
     * @param {Object} options - Callbacks and extra params
     * @param {Function} options.onProgress - Progress callback (percent)
     * @param {Function} options.onSuccess - Success callback (media object)
     * @param {Function} options.onError - Error callback (error)
     * @param {Object} options.extraParams - Extra params for signature request
     */
    async function upload(file, purpose, options = {}) {
        const { onProgress, onSuccess, onError, extraParams = {} } = options;
        
        try {
            // Step 1: Get upload signature
            if (onProgress) onProgress(0);
            const signatureResponse = await getUploadSignature(purpose, extraParams);
            
            if (!signatureResponse.success) {
                throw new Error(signatureResponse.error || 'Failed to get signature');
            }
            
            // Step 2: Upload to Cloudinary
            const cloudinaryResponse = await uploadToCloudinary(
                file, 
                signatureResponse.params,
                onProgress
            );
            
            // Step 3: Save metadata to our server
            const saveResponse = await saveMetadata(cloudinaryResponse, purpose);
            
            if (!saveResponse.success) {
                throw new Error(saveResponse.error || 'Failed to save metadata');
            }
            
            if (onSuccess) {
                onSuccess(saveResponse.media);
            }
            
            return saveResponse.media;
            
        } catch (error) {
            console.error('Upload error:', error);
            if (onError) {
                onError(error);
            }
            throw error;
        }
    }

    /**
     * Create a file input with upload handling
     * 
     * @param {Object} options
     * @param {string} options.purpose - Upload purpose
     * @param {string} options.accept - Accepted file types (e.g., 'image/*')
     * @param {boolean} options.multiple - Allow multiple files
     * @param {Function} options.onProgress
     * @param {Function} options.onSuccess
     * @param {Function} options.onError
     */
    function createUploader(options = {}) {
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = options.accept || 'image/*,video/*';
        input.multiple = options.multiple || false;
        
        input.addEventListener('change', async (e) => {
            const files = Array.from(e.target.files);
            
            for (const file of files) {
                await upload(file, options.purpose || 'other', {
                    onProgress: options.onProgress,
                    onSuccess: options.onSuccess,
                    onError: options.onError,
                    extraParams: options.extraParams,
                });
            }
            
            // Reset input
            input.value = '';
        });
        
        return {
            input,
            open: () => input.click(),
        };
    }

    /**
     * Validate file before upload
     */
    function validateFile(file, options = {}) {
        const errors = [];
        
        // Check file size
        const maxSize = options.maxSize || 100 * 1024 * 1024; // 100MB default
        if (file.size > maxSize) {
            errors.push(`File too large. Maximum size is ${Math.round(maxSize / 1024 / 1024)}MB`);
        }
        
        // Check file type
        if (options.allowedTypes) {
            const fileType = file.type.split('/')[0];
            if (!options.allowedTypes.includes(fileType) && !options.allowedTypes.includes(file.type)) {
                errors.push(`File type not allowed. Allowed: ${options.allowedTypes.join(', ')}`);
            }
        }
        
        return {
            valid: errors.length === 0,
            errors,
        };
    }

    // Public API
    return {
        upload,
        createUploader,
        validateFile,
        getUploadSignature,
    };
})();

// Export for modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = CloudinaryUpload;
}
