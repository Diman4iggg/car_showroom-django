(() => {
    const car = document.querySelector('[data-car-speech]');
    if (!car) return;

    const button = car.querySelector('[data-speech-toggle]');
    const status = car.querySelector('[data-speech-status]');
    const synthesis = window.speechSynthesis;
    if (!synthesis || !window.SpeechSynthesisUtterance) {
        status.textContent = 'Этот браузер не поддерживает озвучку.';
        return;
    }

    const name = car.querySelector('h2').textContent.trim();
    const description = car.querySelector('[itemprop="description"]').textContent.trim();
    const idleLabel = button.textContent;
    let currentSpeech = null;

    function finish(message = '') {
        currentSpeech = null;
        button.textContent = idleLabel;
        status.textContent = message;
    }

    function stop() {
        if (!currentSpeech) return;
        finish();
        synthesis.cancel();
    }

    button.addEventListener('click', () => {
        if (currentSpeech) {
            stop();
            return;
        }

        const speech = new SpeechSynthesisUtterance(`${name}. ${description}`);
        speech.lang = 'ru-RU';
        const russianVoice = synthesis.getVoices().find(voice => /^ru(?:-|$)/i.test(voice.lang));
        if (russianVoice) speech.voice = russianVoice;

        speech.onend = () => {
            if (currentSpeech === speech) finish();
        };
        speech.onerror = event => {
            if (currentSpeech !== speech) return;
            if (event.error === 'canceled' || event.error === 'interrupted') {
                finish();
            } else if (event.error === 'language-unavailable' || event.error === 'voice-unavailable') {
                finish('Для озвучки нужен русский голос в браузере или системе.');
            } else {
                finish('Не удалось воспроизвести описание.');
            }
        };

        currentSpeech = speech;
        button.textContent = 'Остановить озвучку';
        status.textContent = '';
        synthesis.speak(speech);
    });

    window.addEventListener('pagehide', stop);
    button.hidden = false;
})();
