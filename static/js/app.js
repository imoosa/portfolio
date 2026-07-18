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
    const delKey = document.getElementById('delKey');
    if (delKey) {
        delKey.addEventListener('click', () => {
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
    }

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
        document.querySelectorAll('.key').forEach(k => k.style.opacity = '0.5');

        fetch('/api/verify-pin', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ pin: value })
        })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    boxes.forEach(b => b.style.borderColor = 'var(--positive)');
                    setTimeout(() => {
                        window.location = '/dashboard';
                    }, 300);
                } else {
                    errorEl.textContent = 'Incorrect PIN. Please try again.';
                    const pinBoxes = document.querySelector('.pin-boxes');
                    pinBoxes.style.animation = 'shake 0.3s ease-in-out';
                    setTimeout(() => { pinBoxes.style.animation = ''; }, 300);

                    pin = '';
                    boxes.forEach(b => {
                        b.value = '';
                        b.style.borderColor = '';
                    });
                    isSubmitting = false;
                    document.querySelectorAll('.key').forEach(k => k.style.opacity = '1');
                    boxes[0].focus();
                }
            })
            .catch(() => {
                errorEl.textContent = 'Network error. Please try again.';
                isSubmitting = false;
                document.querySelectorAll('.key').forEach(k => k.style.opacity = '1');
            });
    }

    if (boxes.length) {
        setTimeout(() => boxes[0].focus(), 100);
    }
}

// Shake animation used on a failed PIN attempt
const mzShakeStyle = document.createElement('style');
mzShakeStyle.textContent = `
    @keyframes shake {
        0%, 100% { transform: translateX(0); }
        20% { transform: translateX(-10px); }
        40% { transform: translateX(10px); }
        60% { transform: translateX(-6px); }
        80% { transform: translateX(6px); }
    }
`;
document.head.appendChild(mzShakeStyle);
