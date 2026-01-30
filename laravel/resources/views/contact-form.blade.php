{{-- Example Contact Form with AJAX Submission --}}
{{-- Add this to your existing Blade template --}}

<form id="contact-form" class="contact-form">
    @csrf
    
    <div class="form-group">
        <label for="name">Name *</label>
        <input type="text" id="name" name="name" required maxlength="255">
    </div>
    
    <div class="form-group">
        <label for="email">Email *</label>
        <input type="email" id="email" name="email" required maxlength="255">
    </div>
    
    <div class="form-group">
        <label for="phone">Phone</label>
        <input type="tel" id="phone" name="phone" maxlength="20">
    </div>
    
    <div class="form-group">
        <label for="company">Company</label>
        <input type="text" id="company" name="company" maxlength="255">
    </div>
    
    <div class="form-group">
        <label for="message">Message *</label>
        <textarea id="message" name="message" required maxlength="5000" rows="5"></textarea>
    </div>
    
    {{-- Hidden field to track traffic source --}}
    <input type="hidden" name="source" id="source" value="">
    
    <button type="submit" id="submit-btn">Send Message</button>
    
    <div id="form-status" class="form-status" style="display: none;"></div>
</form>

<script>
document.addEventListener('DOMContentLoaded', function() {
    // Capture traffic source from URL params
    const urlParams = new URLSearchParams(window.location.search);
    const source = urlParams.get('utm_source') || urlParams.get('ref') || 'direct';
    document.getElementById('source').value = source;
    
    // Form submission handler
    const form = document.getElementById('contact-form');
    const submitBtn = document.getElementById('submit-btn');
    const statusDiv = document.getElementById('form-status');
    
    form.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        // Disable button to prevent double submission
        submitBtn.disabled = true;
        submitBtn.textContent = 'Sending...';
        statusDiv.style.display = 'none';
        
        const formData = new FormData(form);
        const data = Object.fromEntries(formData.entries());
        
        try {
            const response = await fetch('/api/webhook/contact-form', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Accept': 'application/json',
                    'X-CSRF-TOKEN': document.querySelector('meta[name="csrf-token"]').content
                },
                body: JSON.stringify(data)
            });
            
            const result = await response.json();
            
            if (result.success) {
                statusDiv.className = 'form-status success';
                statusDiv.textContent = result.message;
                statusDiv.style.display = 'block';
                form.reset();
                
                // Optional: Track conversion
                if (typeof gtag === 'function') {
                    gtag('event', 'form_submission', {
                        'event_category': 'contact',
                        'event_label': result.submission_id
                    });
                }
            } else {
                throw new Error(result.message || 'Submission failed');
            }
        } catch (error) {
            statusDiv.className = 'form-status error';
            statusDiv.textContent = 'Something went wrong. Please try again.';
            statusDiv.style.display = 'block';
            console.error('Form submission error:', error);
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Send Message';
        }
    });
});
</script>

<style>
.contact-form {
    max-width: 500px;
    margin: 0 auto;
}

.form-group {
    margin-bottom: 1rem;
}

.form-group label {
    display: block;
    margin-bottom: 0.5rem;
    font-weight: 500;
}

.form-group input,
.form-group textarea {
    width: 100%;
    padding: 0.75rem;
    border: 1px solid #ddd;
    border-radius: 4px;
    font-size: 1rem;
}

.form-group input:focus,
.form-group textarea:focus {
    outline: none;
    border-color: #007bff;
    box-shadow: 0 0 0 2px rgba(0, 123, 255, 0.25);
}

button[type="submit"] {
    width: 100%;
    padding: 1rem;
    background: #007bff;
    color: white;
    border: none;
    border-radius: 4px;
    font-size: 1rem;
    cursor: pointer;
    transition: background 0.2s;
}

button[type="submit"]:hover:not(:disabled) {
    background: #0056b3;
}

button[type="submit"]:disabled {
    background: #ccc;
    cursor: not-allowed;
}

.form-status {
    margin-top: 1rem;
    padding: 1rem;
    border-radius: 4px;
    text-align: center;
}

.form-status.success {
    background: #d4edda;
    color: #155724;
    border: 1px solid #c3e6cb;
}

.form-status.error {
    background: #f8d7da;
    color: #721c24;
    border: 1px solid #f5c6cb;
}
</style>
