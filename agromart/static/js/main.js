// Image preview functionality
function previewImage(input) {
    const preview = document.getElementById('image-preview');
    const previewImg = document.getElementById('preview-img');

    if (input.files && input.files[0]) {
        const reader = new FileReader();

        reader.onload = function(e) {
            previewImg.src = e.target.result;
            preview.style.display = 'block';
        };

        reader.readAsDataURL(input.files[0]);
    } else {
        preview.style.display = 'none';
    }
}

function removeImage() {
    const input = document.getElementById('image');
    const preview = document.getElementById('image-preview');

    input.value = '';
    preview.style.display = 'none';
}

// Drag and drop functionality for file upload
document.addEventListener('DOMContentLoaded', function() {
    const fileUploadAreas = document.querySelectorAll('.file-upload');

    fileUploadAreas.forEach(area => {
        const input = area.querySelector('input[type="file"]');

        // Drag over
        area.addEventListener('dragover', function(e) {
            e.preventDefault();
            area.classList.add('dragover');
        });

        // Drag leave
        area.addEventListener('dragleave', function(e) {
            e.preventDefault();
            area.classList.remove('dragover');
        });

        // Drop
        area.addEventListener('drop', function(e) {
            e.preventDefault();
            area.classList.remove('dragover');

            const files = e.dataTransfer.files;
            if (files.length > 0 && input) {
                input.files = files;
                if (input.onchange) {
                    input.onchange();
                }
            }
        });
    });
    const navbar = document.querySelector('.navbar');

    function updateNavbar() {
        if (window.scrollY > 50) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
    }

    window.addEventListener('scroll', updateNavbar);
    updateNavbar(); // Check on page load

    // Smooth scrolling for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    // Add fade-in animation to elements
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('fade-in-up');
            }
        });
    }, observerOptions);

    // Observe elements for animation
    document.querySelectorAll('.category-section, .product-card, .form-card').forEach(el => {
        observer.observe(el);
    });

    // Mobile menu toggle
    const navbarToggle = document.querySelector('.navbar-toggle');
    const navMenu = document.querySelector('.nav-menu');

    if (navbarToggle && navMenu) {
        navbarToggle.addEventListener('click', function() {
            navMenu.classList.toggle('active');
            this.classList.toggle('active');
        });
    }

    // User menu keyboard and click accessibility
    document.querySelectorAll('.user-menu-toggle').forEach(btn => {
        btn.addEventListener('click', function(e) {
            const menuId = this.getAttribute('aria-controls');
            const menu = document.getElementById(menuId);
            const expanded = this.getAttribute('aria-expanded') === 'true';
            this.setAttribute('aria-expanded', String(!expanded));
            if (menu) menu.setAttribute('aria-hidden', String(expanded));
        });

        btn.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                this.setAttribute('aria-expanded', 'false');
                const menuId = this.getAttribute('aria-controls');
                const menu = document.getElementById(menuId);
                if (menu) menu.setAttribute('aria-hidden', 'true');
                this.focus();
            }
        });
    });

    // Close mobile menu when clicking outside
    document.addEventListener('click', function(e) {
        if (!navbar.contains(e.target) && navMenu.classList.contains('active')) {
            navMenu.classList.remove('active');
            navbarToggle.classList.remove('active');
        }

        // User menu toggles
        const userToggle = e.target.closest('.user-menu-toggle');
        if (!userToggle) {
            // close any open user menus when clicking outside
            document.querySelectorAll('.user-menu-toggle[aria-expanded="true"]').forEach(btn => {
                btn.setAttribute('aria-expanded', 'false');
                const menuId = btn.getAttribute('aria-controls');
                if (menuId) {
                    const menu = document.getElementById(menuId);
                    if (menu) menu.setAttribute('aria-hidden', 'true');
                }
            });
        }
    });

    // Add loading animation to buttons
    document.querySelectorAll('.btn').forEach(btn => {
        btn.addEventListener('click', function(e) {
            if (this.tagName === 'BUTTON' || this.getAttribute('type') === 'submit') {
                this.classList.add('loading');
                this.disabled = true;
            }
        });
    });

    // Product image hover effect
    document.querySelectorAll('.product-card').forEach(card => {
        const img = card.querySelector('.product-image');
        if (img) {
            card.addEventListener('mouseenter', function() {
                img.style.transform = 'scale(1.05)';
            });
            card.addEventListener('mouseleave', function() {
                img.style.transform = 'scale(1)';
            });
        }
    });

    // Form validation enhancement
    document.querySelectorAll('input, textarea, select').forEach(field => {
        field.addEventListener('blur', function() {
            if (this.value.trim() !== '') {
                this.classList.add('has-content');
            } else {
                this.classList.remove('has-content');
            }
        });
    });

    // Star rating interaction
    document.querySelectorAll('.star-rating input').forEach(input => {
        input.addEventListener('change', function() {
            const rating = this.value;
            const form = this.closest('form');
            if (form) {
                // You can add additional logic here for rating feedback
                console.log('Rating selected:', rating);
            }
        });
    });

    // Enable animated underline for active nav links after initial render
    // We add the class slightly after load to allow the transition to animate in
    setTimeout(function() {
        document.documentElement.classList.add('enable-underline-transition');
    }, 60);

    // Subtle navbar entrance animation: add class to trigger CSS transition
    setTimeout(function() {
        const nav = document.querySelector('.navbar');
        if (nav) nav.classList.add('animate-in');
    }, 40); // shorter delay for snappier entrance
});

// Utility functions
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <div class="notification-content">
            <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
            <span>${message}</span>
        </div>
    `;

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.classList.add('show');
    }, 100);

    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => {
            document.body.removeChild(notification);
        }, 300);
    }, 3000);
}

// Add notification styles dynamically
const notificationStyles = `
.notification {
    position: fixed;
    top: 20px;
    right: 20px;
    background: white;
    border-radius: 8px;
    box-shadow: 0 10px 25px rgba(0, 0, 0, 0.1);
    z-index: 10000;
    transform: translateX(100%);
    transition: transform 0.3s ease;
    max-width: 400px;
}

.notification.show {
    transform: translateX(0);
}

.notification-content {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 1rem 1.5rem;
}

.notification-success .fa-check-circle {
    color: #10b981;
}

.notification-error .fa-exclamation-circle {
    color: #ef4444;
}

.notification-info .fa-info-circle {
    color: #3b82f6;
}
`;

const style = document.createElement('style');
style.textContent = notificationStyles;
document.head.appendChild(style);