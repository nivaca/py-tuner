# Registro de cambios

Los cambios de cada versión de py-tuner. Las versiones, con el RPM, la
AppImage, el wheel y el código, están en
[GitHub](https://github.com/nivaca/py-tuner/releases).

## 0.7.1 — 2026-12-17

La AppImage se abre en un Ubuntu recién instalado.

- **La AppImage abre su ventana en sistemas sin las bibliotecas de X11 que
  Qt 6.5 y posteriores necesitan**: en un Ubuntu 22.04 recién instalado,
  que no tiene `libxcb-cursor`, `libxkbcommon-x11` ni otras seis, terminaba
  con “no Qt platform plugin could be initialized”. Ahora las lleva, de
  Debian 10, en `opt/x11-libs/`, fijadas por sus sumas SHA256 y con sus
  avisos de copyright, y `packaging/appimage/x11_libs.py`, al final del
  `sitecustomize.py` de su Python, carga cada una solo si el sistema no la
  tiene (libxkbcommon y su biblioteca x11, juntas). `docs/TERCEROS_es.md`
  las acredita.
- El depósito de Zenodo lleva el código de la etiqueta en un `.zip`
  (`py-tuner-VERSIÓN-source.zip`, hecho con `git archive`, con los
  manuales), con su firma, un `SHA256SUMS` firmado y la clave pública; antes
  era un `.tar.gz`. `tools/zenodo.py` sigue aceptando un depósito con
  `.tar.gz`, como los borradores de antes.
- El guion de publicación (`tools/release.py`) pone la etiqueta con
  nicolasvaughan@proton.me, la dirección de la clave de firma, como la de
  quien etiqueta, para que GitHub la muestre como verificada; los commits
  conservan la suya.

## 0.7.0 — 2026-12-08

Una lectura más quieta, y una nota que se apaga, leída por más tiempo.

- Una lectura más estable y más precisa en cuerdas reales. La fundamental
  de una cuerda real suele mecerse unos cents (baten sus dos planos de
  vibración), mientras sus parciales altas se quedan quietas; y ajustadas
  en un solo cuadro, la altura y la inarmonicidad se compensan una con
  otra. py-tuner aprende ahora, a lo largo de los cuadros de la nota que
  suena, la inarmonicidad de la cuerda y cuán estable es cada parcial, y
  se fía más de las estables. En grabaciones reales de guitarra la lectura
  se mueve un 40 % menos de un cuadro al siguiente, sin más notas falsas.
- Una nota que se apaga se lee durante más tiempo. El nivel fijo bajo el
  cual se ignoran los sonidos es ahora -80 dBFS (era -60), y un sonido
  debe sobresalir 6 dB del ruido aprendido del cuarto (eran 10). Ese
  margen es un ajuste nuevo, «Sobre el ruido» en la ventana y
  `--noise-margin` en la línea de comandos. Una configuración guardada que
  aún tenga el -60 de fábrica toma el nivel nuevo. Una pulsación debe
  pasar ahora la misma puerta, así que un golpe del ruido del cuarto no se
  toma por una.

## 0.6.2 — 2026-12-01

- En español, «línea de comandos» en lugar de «línea de órdenes», en la
  interfaz y en la documentación.
- Las versiones se publican solo en GitHub; el repositorio de Codeberg ya
  no se mantiene al día.

## 0.6.1 — 2026-11-29

- El botón del tono de referencia muestra una negra en lugar de un
  altavoz.

## 0.6.0 — 2026-11-29

Un diapasón.

- Un diapasón, una nota que suena hasta que se detiene: el botón del
  diapasón en la ventana, con una fila para elegir su nota (La, La♯,
  Si...) y su octava, o moverlo un semitono con ♭ y ♯; `k` en la terminal
  (`[` y `]` lo mueven un semitono, `{` y `}` una octava); y `py-tuner fork` en la línea de
  comandos, que suena hasta Ctrl+C. Empieza en la nota del tono de
  referencia (la cuerda fija, o la nota que se muestra, o el La 4), sigue
  a otra cuerda fijada, al La de referencia, a las desviaciones y a la
  cejilla sin que el sonido se corte, y tiene dos armónicos débiles, para
  que las cuerdas graves de un contrabajo se oigan en un altavoz pequeño.
- Los botones del tono, del diapasón y de la configuración son íconos: un
  altavoz, un diapasón y una rueda dentada.
- El README nombra la tecla `r` de la terminal (la respuesta).

## 0.5.0 — 2026-11-28

Las notas graves por un micrófono débil.

- Las notas graves oídas por un micrófono que corta los graves, como el
  de un teléfono o de un portátil, por ejemplo el Mi grave de un bajo, se
  leen en seguida tras pulsar y ya no se pierden mientras se apagan. La
  fundamental de esa cuerda llega débil, y sus parciales altas, que
  suben, hacían parecer el sonido menos periódico de lo que es: ahora la
  claridad se juzga también sobre las parciales bajas de la altura
  hallada. El nivel que compara la puerta de ruido se mide solo en la
  banda de las notas, donde el ruido del cuarto es menor. Con un Mi 1
  sintético de bajo tras un paso alto a 200 Hz y ruido 20 dB abajo, la
  primera lectura llegó a los 0,1 s y no a los 0,6, y la nota estuvo en
  pantalla el 98 % del tiempo y no el 64 %. En las grabaciones reales de
  guitarra nada empeoró.
- La barra de nivel muestra ese nivel en la banda de las notas, que en un
  cuarto ruidoso queda algunos decibelios bajo el de antes.

## 0.4.0 — 2026-11-27

Una respuesta estable para el contrabajo.

- Una respuesta estable para el contrabajo (`--response steady`, `r` en la
  terminal, Respuesta en la configuración): se deja fuera el primer medio
  segundo de cada pulsación mientras la nota sigue en pantalla, la lectura
  promedia al menos 1,5 s, la aguja se mueve más despacio y, con las
  cuerdas de un instrumento, se sigue leyendo la cola débil. En cuerdas
  sintéticas de contrabajo, la lectura se movió 2 cents dentro de una
  pulsación en lugar de 11, y 1,2 en lugar de 3,5 en una nota con arco. La
  respuesta normal no cambia.

## 0.3.0 — 2026-11-27

El ruido del cuarto, un espectro y una aguja más fina.

- La ventana ya no cae al cerrarse (SIGBUS o SIGABRT al salir): se borra
  mientras Qt sigue entero.
- El ruido del cuarto, aprendido mientras no suena nada: lo que no lo supera
  en 10 dB se ignora (se puede quitar). En las grabaciones de guitarra, ya
  ninguna nota falsa en modo guitarra.
- El espectro, con sus picos más claros nombrados y los armónicos de la
  nota buscada marcados, en la ventana y en la terminal (`f`).
- Una escala fina para la aguja, donde los últimos 5 cents ocupan la mitad
  de cada lado (`--needle fine`, `g` en la terminal).

## 0.2.0 — 2026-11-27

La nota correcta en cuerdas reales, y un estroboscopio de verdad.

- Menos notas equivocadas en cuerdas reales: una decisión de la octava y la
  duodécima por los armónicos de cada candidato, una nota nueva sin
  pulsación espera (más si es armónico o subarmónico de la que suena), y con
  cuerdas la búsqueda se queda cerca de ellas. En once grabaciones de
  guitarra, una nota falsa donde había quince. La nota o cuerda elegida se
  mantiene hasta 10 cents pasada la mitad hacia la siguiente.
- Un estroboscopio de verdad: cada banda sigue la fase de una parcial, en
  modo vernier (la parcial más clara a tres velocidades) o de armónicos (las
  parciales 1, 2 y 3), y se apaga cuando la parcial se pierde en el ruido.
- La historia de la desviación, en la ventana y en la terminal.
- Desviaciones por nota, los nombres transpuestos, una cejilla y un tono de
  referencia (`py-tuner tone`, el botón Tono, `p` en la terminal).
- El crédito a los afinadores de donde vienen estas ideas: Strobie, Entropy
  Piano Tuner, Tuneo y pianito (docs/TERCEROS_es.md).
- `--once` espera una lectura de al menos 0,3 segundos de sonido antes de
  darla por estable (con uno o dos cuadros, una errada podía pasar, como en
  una máquina lenta), y un cuadro más corto de lo que pide el análisis, o cuyos
  armónicos no concuerdan con su período, no da lectura en vez de dar una
  mala.
- Imágenes de la interfaz de terminal y de la línea de comandos, en los
  README y los manuales (tools/terminal_images.py).

## 0.1.0 — 2026-11-27

La primera versión.

- Un afinador para guitarra, bajo, contrabajo y violín, con sus afinaciones
  habituales y otras, y un modo cromático; afinaciones propias en la
  configuración.
- La altura a partir de todos los armónicos de la cuerda, con su
  inarmonicidad: a unas centésimas de cent en una cuerda estable.
- Un La de referencia de 380 a 480 Hz, en décimas de hercio.
- Aguja y estroboscopio, en una ventana (PySide6), en la terminal a
  pantalla completa (curses) y en la línea de comandos, que además mide una
  grabación WAV nota por nota.
- Nombres de las notas en inglés, latinos o alemanes, con sostenidos,
  bemoles o ambos (F♯/G♭); la interfaz en inglés o en español.
