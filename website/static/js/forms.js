// Load reCAPTCHA only when a visitor interacts with a protected form.
(() => {
    const widgets = new WeakMap();
    let api;

    function loadAPI() {
        if (!api) {
            api = new Promise((resolve, reject) => {
                window.greenAIRecaptchaReady = () => resolve(window.grecaptcha);
                const script = document.createElement('script');
                script.src = 'https://www.google.com/recaptcha/api.js?onload=greenAIRecaptchaReady&render=explicit';
                script.async = true;
                script.onerror = () => reject(new Error('Verification could not load. Please try again.'));
                document.head.appendChild(script);
            }).catch(error => { api = undefined; throw error; });
        }
        return api;
    }

    async function getWidget(form) {
        const captcha = await loadAPI();
        if (!widgets.has(form)) {
            const button = form.querySelector('[data-sitekey]');
            const container = document.createElement('div');
            form.appendChild(container);
            widgets.set(form, captcha.render(container, {
                sitekey: button.dataset.sitekey,
                size: 'invisible',
                callback: token => window[button.dataset.callback](token),
            }));
        }
        return widgets.get(form);
    }

    window.greenAIExecuteCaptcha = async selector => {
        const form = document.querySelector(selector);
        const button = form.querySelector('[data-sitekey]');
        if (button.disabled) return;
        button.disabled = true;
        try {
            const widget = await getWidget(form);
            await window.grecaptcha.execute(widget);
        } catch (error) {
            let message = form.querySelector('.captcha-error');
            if (!message) {
                message = document.createElement('p');
                message.className = 'captcha-error';
                message.setAttribute('role', 'alert');
                form.appendChild(message);
            }
            message.textContent = 'Verification could not load. Please try again.';
        } finally {
            button.disabled = false;
        }
    };

    window.greenAIResetCaptcha = selector => {
        const form = document.querySelector(selector);
        if (widgets.has(form)) window.grecaptcha.reset(widgets.get(form));
    };

    document.addEventListener('focusin', event => {
        const form = event.target.closest('form');
        if (form && form.querySelector('[data-sitekey]')) getWidget(form).catch(() => {});
    });
})();
