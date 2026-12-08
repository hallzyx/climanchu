# Reglas del proyecto Climanchu (para cualquier sesión o subagente)

Estas reglas las fijó la persona dueña del proyecto. Son **no negociables**: solo se omiten si ella lo pide
explícitamente, en ese momento y para ese caso.

## 1. Los elementos respiran (diseño de interfaz)
- Entre bloques de interfaz nunca se comprime el espacio para «hacer caber» algo en pantalla. **El scroll es
  preferible a la compresión.** Esto aplica a toda página, componente, diálogo, tabla o página nueva, y también al
  mapa y a lo que se incruste en él.
- Los espacios salen de los tokens de `app/tokens.py` (grupo `RESPIRACION` y la escala de espaciado); no se usan
  valores sueltos. Los mínimos entre bloques, el padding de filas y la separación de columnas están en esos tokens
  y se documentan en la página «Sistema de diseño» (`/diseno`).
- No se añade CSS de compactación acotado a una sola página. Si algo no cabe, se acorta el contenido o se pasa a
  divulgación progresiva (desplegable, diálogo, otra página), no se aprieta.
- Antes de dar por terminado un cambio visual: capturar a 1366×768 y 390×844, mirar las capturas y comprobar que
  ninguna zona quedó pegada.

## 2. Otras reglas de diseño ya acordadas
- Nada de «AI slop»: sin bordes laterales de color en avisos, sin gradientes de neón, sin tarjetas idénticas
  apiladas, sin emojis como iconos. Un solo set de iconos.
- Paleta: gris plomo rata neutro-cálido (nunca azulado), naranja terracota como identidad, motivos andinos
  geométricos solo como acento y nunca detrás de texto corrido. El naranja de marca no codifica riesgo y no se
  confunde con el ámbar del semáforo.
- Legibilidad primero: texto base ≥ 16–17 px, contraste AA, una idea por bloque. Avisos largos en divulgación
  progresiva sin perder la información.

## 3. Reglas de dominio (no se rompen por estética)
- Niveles de exposición rojo/ámbar/verde/«pendiente» siempre con color + símbolo + texto. «Pendiente» nunca
  significa «sin riesgo». Un dato que falta nunca se muestra como cero.
- Los avisos obligatorios se compactan, no se eliminan: requerimiento preliminar y editable, el evaluador (EDAN)
  decide, cifras de referencia (INDECI) por confirmar, datos de demostración ficticios, privacidad, Climanchu no
  reparte bienes.

## 4. Flujo de trabajo acordado
- Todo el trabajo y la comunicación, en español. Commits en inglés, convencionales (`feat:`, `fix:`, `docs:`).
- La implementación de interfaz se delega a un subagente Opus; la lógica de dominio y las pruebas, no.
- Se hace commit y push a `main`; si algo no gusta, se revierte con un commit aparte.
- Los tests (`python3 -m pytest -q`) deben quedar en verde; no se debilitan para que pasen.
