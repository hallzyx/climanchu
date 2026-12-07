"""Servidor de autorización OAuth 2.1 de UN SOLO DUEÑO, embebido en el servicio MCP.

El dueño (quien despliega Climanchu) inicia sesión con una contraseña en una página de este mismo servicio y aprueba cada
conector (p. ej. Claude). Se apoya en las rutas estándar del SDK de MCP (registro dinámico de clientes, /authorize, /token,
/revoke) y aporta el almacenamiento, el login y la pantalla de consentimiento. No hay cuentas de usuario ni registro.
"""
