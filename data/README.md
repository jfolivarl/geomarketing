# Datos

| Carpeta | Contenido | ¿Se sube al repositorio? |
|---|---|---|
| `manual/` | Datos mantenidos a mano. `marcas.csv`: oficinas físicas de las grandes cadenas (marca, dirección, código postal y fuente). | Sí |
| `raw/` | Copias de las descargas de cada ejecución, para poder repetirla sin conexión. | No (`.gitignore`) |
| `processed/` | Registro de cada ejecución (`manifest.json`, Fase 4). | Sí |

El resultado que lee la web, `datos.js`, se queda en la raíz del repositorio para no cambiar la dirección pública.
Licencias en [LICENSE-DATA.md](../LICENSE-DATA.md).
