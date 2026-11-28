# Índice de módulos JARVIS
# Regla: un módulo CERRADO no se modifica. Cambios nuevos = archivo nuevo.

| Módulo | Archivo | Función | Estado |
|---|---|---|---|
| Chat general | router/router.py | Responde cualquier mensaje | CERRADO - probado OK |
| Visión (capturas adjuntas) | modulos/vision_modulo.py | Describe imágenes adjuntas | CERRADO - probado OK |
| Cámara | router/vision.py | Detecta si eres tú frente a la cámara | CERRADO - probado OK |
| Word | modulos/word_modulo.py | Documentos Word con tema real | CERRADO - probado OK |
| PowerPoint | modulos/pptx_modulo.py | Presentaciones con diapositivas reales | CERRADO - probado OK |
| Excel | modulos/excel_modulo.py | Hojas Excel con tabla real | CERRADO - probado OK |
| Eventos Calendar (crear) | router/eventos_seguro.py | Crear evento con confirmo | CERRADO - probado OK |
| Acciones Gmail | router/confirmar.py | Enviar/borrador/papelera con "confirmo" | PENDIENTE de probar |
| Búsqueda web | modulos/web_modulo.py | DuckDuckGo + resumen | PENDIENTE - responde pero la respuesta es vaga, no investiga bien |
| Personalidad | (dentro de router.py) | Identidad y perfil | PENDIENTE (bug: "No te preocupes") |
| Imágenes (Lemonade) | (AnythingLLM + Lemonade) | /img con SDXL-Turbo | PENDIENTE |







