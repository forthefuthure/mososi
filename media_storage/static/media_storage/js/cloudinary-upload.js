/**
 * Cloudinary Direct Upload Module - UNSIGNED UPLOAD VERSION
 * 
 * For unsigned uploads with upload presets (no signature needed)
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

    // Get CSRF token from multiple sources
    function getCSRFToken() {
        // Try to get from cookie first
        const cookie = document.cookie.split(';').find(c => c.trim().startsWith('csrftoken='));
        if (cookie) {
            return cookie.split('=')[1];
        }
        
        // Try to get from meta tag
        const metaTag = document.querySelector('meta[name="csrf-token"]');
        if (metaTag) {
            return metaTag.getAttribute('content');
        }
        
        // Try to get from hidden input in form
        const csrfInput = document.querySelector('input[name="csrfmiddlewaretoken"]');
        if (csrfInput) {
            return csrfInput.value;
        }
        
        console.error('CSRF token not found!');
        return '';
    }

    /**
     * Get upload configuration from server
     * Returns upload_preset and cloud_name
     */
    async function getUploadConfig(purpose, extraParams = {}) {
        const params = new URLSearchParams({ purpose, ...extraParams });
        const response = await fetch(`/media/upload/signature/?${params}`, {
            headers: {
                'X-CSRFToken': getCSRFToken(),
            }
        });
        
        if (!response.ok) {
            throw new Error('Failed to get upload configuration');
        }
        
        return response.json();
    }

    /**
     * Upload file directly to Cloudinary using UNSIGNED upload (with preset)
     * 
     * For unsigned uploads, we ONLY need:
     * - file: The file to upload
     * - upload_preset: The preset name from Cloudinary
     * - cloud_name: Your Cloudinary cloud name
     * 
     * NO signature, NO timestamp, NO api_key needed!
     */
    async function uploadToCloudinary(file, config, onProgress) {
        return new Promise((resolve, reject) => {
            const formData = new FormData();
            
            // REQUIRED for unsigned uploads
            formData.append('file', file);
            formData.append('upload_preset', config.upload_preset);
            
            // Build upload URL
            const uploadUrl = `https://api.cloudinary.com/v1_1/${config.cloud_name}/image/upload`;
            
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
                        console.error('Cloudinary upload error:', error);
                        console.error('Full response:', xhr.responseText);
                        // Better error extraction
                        let errorMsg = 'Upload failed';
                        if (error.error && error.error.message) {
                            errorMsg = error.error.message;
                        } else if (error.message) {
                            errorMsg = error.message;
                        } else {
                            errorMsg = `Upload failed: ${xhr.status} - ${xhr.statusText}`;
                        }
                        reject(new Error(errorMsg));
                    } catch (e) {
                        reject(new Error(`Upload failed: ${xhr.status} - ${xhr.responseText || xhr.statusText}`));
                    }
                }
            });
            
            xhr.addEventListener('error', () => {
                reject(new Error('Network error during upload'));
            });
            
            xhr.open('POST', uploadUrl);
            xhr.send(formData);
        });
    }

    /**
     * Save upload metadata to our server
     */
    async function saveMetadata(cloudinaryResponse, purpose) {
        console.log('saveMetadata called with purpose:', purpose);
        console.log('Sending data:', {
            public_id: cloudinaryResponse.public_id,
            secure_url: cloudinaryResponse.secure_url,
            purpose: purpose
        });
        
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
     * @param {Object} options.extraParams - Extra params for config request
     */
    async function upload(file, purpose, options = {}) {
        const { onProgress, onSuccess, onError, extraParams = {} } = options;
        
        try {
            // Step 1: Get upload config (preset name and cloud name)
            if (onProgress) onProgress(0);
            const configResponse = await getUploadConfig(purpose, extraParams);
            
            if (!configResponse.success) {
                throw new Error(configResponse.error || 'Failed to get upload configuration');
            }
            
            const config = configResponse.params;
            
            // Validate we have required config
            if (!config.upload_preset) {
                throw new Error('No upload preset configured. Please check your Cloudinary settings.');
            }
            if (!config.cloud_name) {
                throw new Error('No cloud name configured. Please check your Cloudinary settings.');
            }
            
            console.log('Uploading with preset:', config.upload_preset);
            
            // Step 2: Upload to Cloudinary (unsigned - no signature needed!)
            const cloudinaryResponse = await uploadToCloudinary(
                file, 
                config,
                onProgress
            );
            
            console.log('Cloudinary upload successful:', cloudinaryResponse.public_id);
            console.log('Full Cloudinary response:', cloudinaryResponse);
            
            // Step 3: Save metadata to our server
            console.log('About to save metadata...');
            let saveResponse;
            try {
                saveResponse = await saveMetadata(cloudinaryResponse, purpose);
                console.log('Save metadata response:', saveResponse);
                
                if (!saveResponse.success) {
                    throw new Error(saveResponse.error || 'Failed to save metadata');
                }
            } catch (saveError) {
                console.error('ERROR saving metadata:', saveError);
                throw saveError;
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
        getUploadConfig,
    };
})();

// Export for modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = CloudinaryUpload;
}
