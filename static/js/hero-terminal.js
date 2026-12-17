(() => {
    'use strict';

    const output = document.getElementById('terminalTyping');
    if (!output) return;

    const command = 'python solve.py';
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let index = 0;
    let timeoutId = null;

    function typeNextCharacter() {
        if (index >= command.length) return;
        output.textContent += command.charAt(index);
        index += 1;
        timeoutId = window.setTimeout(typeNextCharacter, 92 + Math.random() * 65);
    }

    function showCommandImmediately() {
        if (timeoutId !== null) {
            window.clearTimeout(timeoutId);
            timeoutId = null;
        }
        output.textContent = command;
        index = command.length;
    }

    if (reduceMotion.matches) {
        showCommandImmediately();
    } else {
        timeoutId = window.setTimeout(typeNextCharacter, 550);
    }

    if (typeof reduceMotion.addEventListener === 'function') {
        reduceMotion.addEventListener('change', () => {
            if (reduceMotion.matches) showCommandImmediately();
        });
    } else {
        reduceMotion.addListener(() => {
            if (reduceMotion.matches) showCommandImmediately();
        });
    }
})();
