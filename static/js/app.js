function initPinScreen() {
    const boxes = document.querySelectorAll('.pin-box');
    const errorEl = document.getElementById('pinError');
    let pin = '';
    let isSubmitting = false;

    // Keypad button clicks
    document.querySelectorAll('.key[data-key]').forEach(btn => {
        btn.addEventListener('click', () => {
            if (isSubmitting) return;
            if (pin.length < 4) {
                pin += btn.dataset.key;
                boxes[pin.length - 1].value = btn.dataset.key;
                errorEl.textContent = '';
                // Auto-focus animation
                if (pin.length < 4) {
                    boxes[pin.length].focus();
                }
            }
            if (pin.length === 4) {
                submitPin(pin);
            }
        });
    });

    // Delete key
    document.getElementById('delKey').addEventListener('click', () => {
        if (isSubmitting) return;
        if (pin.length > 0) {
            boxes[pin.length - 1].value = '';
            pin = pin.slice(0, -1);
            errorEl.textContent = '';
            if (pin.length > 0) {
                boxes[pin.length - 1].focus();
            }
        }
    });

    // Keyboard support
    document.addEventListener('keydown', (e) => {
        if (isSubmitting) return;
        if (e.key >= '0' && e.key <= '9' && pin.length < 4) {
            pin += e.key;
            boxes[pin.length - 1].value = e.key;
            errorEl.textContent = '';
            if (pin.length === 4) {
                submitPin(pin);
            }
        } else if (e.key === 'Backspace' && pin.length > 0) {
            boxes[pin.length - 1].value = '';
            pin = pin.slice(0, -1);
            errorEl.textContent = '';
        }
    });

    function submitPin(value) {
        isSubmitting = true;
        // Disable all keys
        document.querySelectorAll('.key').forEach(k => k.style.opacity = '0.5');
        
        fetch('/api/verify-pin', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ pin: value })
        })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                // Success animation
                boxes.forEach(b => b.style.borderColor = '#4ade80');
                setTimeout(() => {
                    window.location = '/dashboard';
                }, 300);
            } else {
                errorEl.textContent = '❌ Incorrect PIN. Try 1234 for this demo.';
                // Shake animation
                document.querySelector('.pin-boxes').style.animation = 'shake 0.3s ease-in-out';
                setTimeout(() => {
                    document.querySelector('.pin-boxes').style.animation = '';
                }, 300);
                // Reset
                pin = '';
                boxes.forEach(b => {
                    b.value = '';
                    b.style.borderColor = '';
                });
                isSubmitting = false;
                document.querySelectorAll('.key').forEach(k => k.style.opacity = '1');
                // Focus first box
                boxes[0].focus();
            }
        })
        .catch(() => {
            errorEl.textContent = 'Network error. Please try again.';
            isSubmitting = false;
            document.querySelectorAll('.key').forEach(k => k.style.opacity = '1');
        });
    }

    // Focus first box on load
    if (boxes.length) {
        setTimeout(() => boxes[0].focus(), 100);
    }
}

// Add shake animation dynamically
const style = document.createElement('style');
style.textContent = `
    @keyframes shake {
        0%, 100% { transform: translateX(0); }
        20% { transform: translateX(-10px); }
        40% { transform: translateX(10px); }
        60% { transform: translateX(-6px); }
        80% { transform: translateX(6px); }
    }
`;
document.head.appendChild(style);