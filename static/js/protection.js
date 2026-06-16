// protection.js - Модуль клиентской защиты от копирования

(function() {
    'use strict';
    
    // Конфигурация
    const CONFIG = {
        selectionThreshold: 500,        // порог выделения текста (символы)
        rapidExitThreshold: 5,          // порог быстрого ухода (секунды)
        reportThrottleMs: 5000,         // минимальный интервал между отчётами (мс)
    };
    
    let lastReportTime = 0;
    let enterTime = Date.now();
    
    // Функция отправки события на сервер
    function sendEvent(eventType, additionalData = {}) {
        fetch('/log_event', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                event_type: eventType,
                page_url: window.location.href,
                additional_data: additionalData,
                timestamp: Date.now()
            })
        }).catch(err => console.warn('Ошибка отправки события:', err));
    }
    
    // 1. Блокировка контекстного меню
    document.addEventListener('contextmenu', function(e) {
        e.preventDefault();
        return false;
    });
    
    // 2. Блокировка выделения текста через CSS + JS
    document.addEventListener('selectstart', function(e) {
        e.preventDefault();
        return false;
    });
    
    // 3. Блокировка copy и cut
    document.addEventListener('copy', function(e) {
        e.preventDefault();
        sendEvent('copy_attempt', { method: 'browser_event' });
        return false;
    });
    
    document.addEventListener('cut', function(e) {
        e.preventDefault();
        return false;
    });
    
    // 4. Блокировка клавиатурных комбинаций (Ctrl+C, Ctrl+V, Ctrl+X, Ctrl+S)
    document.addEventListener('keydown', function(e) {
        const ctrlOrCmd = e.ctrlKey || e.metaKey;
        
        if (ctrlOrCmd && (e.key === 'c' || e.key === 'C' || 
                          e.key === 'v' || e.key === 'V' ||
                          e.key === 'x' || e.key === 'X' ||
                          e.key === 's' || e.key === 'S')) {
            e.preventDefault();
            
            if (e.key === 'c' || e.key === 'C') {
                sendEvent('copy_attempt', { method: 'keyboard' });
            }
            return false;
        }
        
        // Блокировка F12 и Ctrl+Shift+I (инструменты разработчика) - опционально
        if (e.key === 'F12' || (ctrlOrCmd && e.shiftKey && e.key === 'I')) {
            e.preventDefault();
            return false;
        }
    });
    
    // 5. Отслеживание выделения большого объёма текста
    document.addEventListener('selectionchange', function() {
        const selection = window.getSelection();
        if (selection && selection.toString().length > 0) {
            const selectedText = selection.toString();
            const length = selectedText.length;
            
            if (length > CONFIG.selectionThreshold && (Date.now() - lastReportTime) > CONFIG.reportThrottleMs) {
                lastReportTime = Date.now();
                sendEvent('large_selection', { selection_length: length });
            }
        }
    });
    
    // 6. Отслеживание быстрого ухода со страницы
    window.addEventListener('beforeunload', function() {
        const timeSpent = (Date.now() - enterTime) / 1000;
        if (timeSpent < CONFIG.rapidExitThreshold) {
            // sendBeacon требует правильные заголовки
            const data = JSON.stringify({
                event_type: 'rapid_exit',
                page_url: window.location.href,
                additional_data: { time_spent_seconds: timeSpent },
                timestamp: Date.now()
            });
            // Используем Blob с правильным типом контента
            const blob = new Blob([data], {type: 'application/json'});
            navigator.sendBeacon('/log_event', blob);
        }
    });
    
    console.log('Модуль защиты контента активирован');
})();