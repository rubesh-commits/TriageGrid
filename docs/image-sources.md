# Aerial Image Sources & Licences

The bundled UAV frames in `app/data/frames/` are openly licensed real aerial flood photographs. Their pose metadata in `app/data/flight_metadata.json` is **simulated** (`constellation: "NAVIC"`, `source: "simulated"`) and is not the photographs' original geolocation.

| Frame ID | File | Source URL | Licence | Resolution |
|---|---|---|---|---|
| `uav-f-0001` | `app/data/frames/uav-f-0001.jpg` | https://commons.wikimedia.org/wiki/File:River_Severn_in_flood_in_Shrewsbury_(geograph_7682355).jpg | CC BY-SA 2.0 | 5472 × 3648 |
| `uav-f-0002` | `app/data/frames/uav-f-0002.jpg` | https://commons.wikimedia.org/wiki/File:River_Severn_in_flood_in_Shrewsbury_(geograph_7682662).jpg | CC BY-SA 2.0 | 3840 × 2116 |
| `uav-f-0003` | `app/data/frames/uav-f-0003.jpg` | https://commons.wikimedia.org/wiki/File:Luchtfoto_(hoogte1600_meter)_van_ondergelopen_land_bij_Amersfoort,_SFA022813679.jpg | Public domain | 3544 × 2514 |
| `uav-f-0004` | `app/data/frames/uav-f-0004.jpg` | https://commons.wikimedia.org/wiki/File:Aerial_photograph_of_2019_Toki_River_flood_-_GSI_Saitama_50286.jpg | CC BY 4.0 (国土地理院 / GSI) | 8256 × 5504 |
| `uav-f-0005` | `app/data/frames/uav-f-0005.jpg` | https://commons.wikimedia.org/wiki/File:Aerial_photograph_of_2019_Toki_River_flood_-_GSI_Saitama_50290.jpg | CC BY 4.0 (国土地理院 / GSI) | 8256 × 5504 |

## Object Detection Model

- **Model**: `yolox_nano.onnx` (`app/models/yolox_nano.onnx`)
- **Source**: https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_nano.onnx
- **Licence**: Apache-2.0
