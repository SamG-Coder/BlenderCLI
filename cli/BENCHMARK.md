# Blender CLI performance

Measured locally on Windows x64, Ryzen 7 9800X3D and RTX 5080. All times in milliseconds. The same Python car recipe ran over each route. No LLM inference time is included.

* **stock** uses Blender 5.2.1 LTS and upstream Blender MCP 7bb4106 over MCP stdio, the add-on socket and the GUI thread. The benchmark starts an isolated desktop process and disables telemetry and update checks.
* **direct** uses this Blender 5.4.0 Alpha fork at upstream base 233c5ae4, via a persistent JSON Lines pipe.
* **bridge** uses the same fork behind the single-tool FastMCP benchmark adapter.
* **poll** changes the stock server's drain timer from 50 ms to 1 ms in one disposable process. This isolates the wait for the GUI thread. See [the upstream queue](https://github.com/ahujasid/blender-mcp/blob/7bb410676253997ff174edc08a460f7e49baeeea/addon.py#L1660-L1699).

Ready includes startup, client setup and one version query. Ping is print(42) over 20 calls, edit is a frame change over 12 calls, batch is 20 frame changes in a single request over 5 calls. Car includes clearing and rebuilding the scene in one request over 5 calls. Inside measures the same script from within Python. Render uses 2 CPU Cycles renders at 720 × 450 with 8 samples. Timings are medians except ready and save which are single observations. Small differences and cold starts vary. Versions differ between stock and the fork. Compare direct with bridge to isolate the additional MCP layer on the same build.

| Route | Recipe | Ready | Ping | Edit | Batch | Car | Inside | Render | Save |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | baseline | 2138.8 | 54.247 | 54.221 | 54.766 | 824.391 | 788.496 | 1205.182 | 59.517 |
| direct | baseline | 238.5 | 0.039 | 0.146 | 0.103 | 744.817 | 741.525 | 905.299 | 6.938 |
| bridge | baseline | 1044.2 | 1.627 | 1.584 | 1.71 | 740.954 | 736.211 | 872.608 | 8.799 |
| stock | optimized | 2011.1 | 54.642 | 52.496 | 52.306 | 218.315 | 185.715 | 979.09 | 50.067 |
| direct | optimized | 238.5 | 0.047 | 0.164 | 0.13 | 195.04 | 192.191 | 917.881 | 7.125 |
| bridge | optimized | 1039.4 | 1.454 | 1.419 | 1.502 | 200.263 | 194.924 | 881.397 | 10.022 |
| stock | data | 2046.7 | 53.854 | 52.262 | 53.278 | 168.303 | 129.637 | 957.702 | 61.863 |
| direct | data | 249.8 | 0.067 | 0.088 | 0.14 | 134.399 | 131.266 | 949.712 | 7.521 |
| bridge | data | 1247.2 | 1.734 | 1.717 | 1.761 | 158.317 | 152.598 | 966.32 | 10.599 |
| poll | data | 2074.7 | 5.552 | 4.541 | 4.643 | 146.705 | 118.97 | 880.802 | 44.413 |
| stock | manifold | 1907.1 | 53.172 | 53.106 | 54.036 | 84.753 | 48.184 | 935.845 | 51.887 |
| direct | manifold | 247.8 | 0.061 | 0.096 | 0.185 | 48.81 | 45.516 | 912.487 | 9.223 |
| bridge | manifold | 1095.8 | 1.424 | 1.559 | 1.602 | 51.004 | 45.829 | 905.747 | 9.056 |

## Findings

1. The baseline invoked primitive operators for every part. The optimized recipe copied matching primitive meshes, avoiding repeated dependency graph updates. The data recipe reused one unit cylinder across sizes and created studio objects through data APIs.
2. The manifold recipe used Blender's Manifold Boolean solver for the closed wheel-well cutters. It is the default for this example. Blender's Exact solver remains available. The large construction gains apply to all routes.
3. The timer control reduced a warm stock ping from 53.854 to 5.552 ms. A single batch of edits amortizes this wait. Keep the CLI alive for frequent small requests. Cycles dominated render time on every route.
4. Separately, a single native scan of the blend file replaced one scan per ID type. On a 20,000-object file median process lifetime went from 140.995 to 124.371 ms over seven launches. Removing duplicate Python position checks reduced warm car validation from 47.312 to 7.282 ms over 21 calls. Native validation still rejects non-finite vertices. No matched clean upstream compile was timed.

## Model review

The last model from each of the 13 runs matched on mesh names, vertex and face counts, material names and world bounds rounded to four decimals. Each had 174 objects, 138 evaluated meshes, 47,368 vertices, 43,872 faces and four tires reaching Z = 0. Validation checked temporary evaluated meshes. These checks do not prove identical vertices or pixels.

My visual rating is 8/10 for the stylized exterior across routes. The wheel fit, silhouette, trim and studio lighting read well. The dark opaque cabin lacks a detailed interior and the body surfaces are angular. Earlier vent placement and windshield glare were model issues. An apparent tire gap came from scoring in local coordinates. The initial selection and add-on registration errors came from the CLI.

## Reproducing the comparison

The local out directory contains raw JSON, logs, renders, the upstream add-on clone and an isolated Python environment. With that environment installed, run from the repository root. The stock executable defaults to D:/Blender/blender.exe and can be overridden with STOCK_BLENDER. Only use trusted inputs since the temporary local MCP server executes Python.

```powershell
foreach ($v in 'baseline','optimized','data','manifold') {
    foreach ($m in 'stock','direct','bridge') {
        .\out\bench-env\Scripts\python.exe checks/compare.py $m 5 $v
    }
}
.\out\bench-env\Scripts\python.exe checks/compare.py poll 5 data
py -3.12 checks/report.py
```

For a new benchmark environment, clone https://github.com/ahujasid/blender-mcp into out/blender-mcp at 7bb410676253997ff174edc08a460f7e49baeeea and install that checkout into a Python 3.12 virtual environment at out/bench-env with pip install -e out/blender-mcp.
