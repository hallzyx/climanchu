"""Interfaz para agentes: servidor MCP de solo lectura sobre las reglas de Climanchu.

Capas (la dependencia va siempre hacia adentro):
  tools.py / server.py / http.py  ->  application (casos de uso)  ->  domain (reglas)  ->  model
  auth/                            ->  proveedores de inicio de sesión, intercambiables y registrables por nombre
"""
