# 3D půdorys bytu 3+1

Model bytu v Blenderu postavený podle plánku a fotek.

![Kuchyň](rendery/interier/kuchyn_1.png)

- `byt_3+1.blend` – základní 3D půdorys
- `byt_3+1_interier.blend` – interiér podle fotek
- `fotky/` – plánek a fotky bytu
- `textury/` – dub, obklad a dlažba vytažené z fotek
- `rendery/` – rendery; `rendery/interier/nahledy/` jsou náhledy v nízkém rozlišení

## Spuštění

Je potřeba Blender 4.5 LTS a Python s knihovnami `numpy` a `Pillow`.

```
python textury.py
blender -b --factory-startup --python-exit-code 1 -P interier.py
blender -b --factory-startup --python-exit-code 1 -P interier.py -- kuchyn_1 koupelna_1
```

Bez parametrů se vyrenderují všechny pohledy, jinak jen ty vyjmenované.
