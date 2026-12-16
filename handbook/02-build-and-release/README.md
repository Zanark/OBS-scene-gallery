# 02 / Why does a download need preparation?

An OBS image source on a streamer's machine ultimately needs a real local path. At authoring time only the asset's basename is known; checking in an author's absolute path would leak local details and break portability. The ZIP ships a path token and the files, while preparation replaces each token with a path below the extracted `assets` folder. This is cheaper and more portable than distributing a private OBS profile. The trade-off is one explicit preparation step. [G2, G3]

```mermaid
flowchart TD
    C[Scene catalogue and approved art] --> B[Build and compose default layers]
    B --> Z[ZIP: template, source images and manual]
    B --> S[Pages: previews, downloads and manuals]
    Z --> R[Prepare using extracted folder]
    R --> I[Import JSON in OBS]
```

**Binding algorithm.** Walk sources once, rewrite the image sources only and keep all IDs/layer settings unchanged. The script validates that each image basename fits the pack naming rule and resolves to a file; it then writes UTF-8 JSON. For *n* sources and *m* image sources, it does *n* visits and *m* filesystem existence checks. Invalid or missing paths stop the script before writing JSON. If the file exists but has different bytes, the script refuses to overwrite it. The offline browser variant uses a user-supplied path and cannot promise a file exists there. [G3]

**Worked example.** Move an extracted pack to a directory with spaces. Rerun the script in the new folder; its output JSON points to `assets` beside the script. Move the folder again after importing into OBS: now OBS still has the old paths. If you have customized the scene collection, use OBS's missing-files dialog to repair paths in place instead of losing your edits.

**Predict.** Will publishing the ZIP configure a streamer's microphone? **Answer:** No. Public inputs end at the visual kit and source placeholders. Neither the gallery nor the preparation tool reads an OBS profile, sets a streaming key, or chooses a device. [G2, G3, G5]

## Rebuild

On Windows, use a dedicated Python environment, install `requirements.txt`, and run `python tools\build.py` with the checked-in `art` inputs. Use `--out` for an isolated candidate. Compare the candidate against the current gallery, check every download/preview and inspect both manuals before promoting the revised `docs` folder. Use `python tools\verify.py` for package, site and PDF checks (the PDF check also needs PyMuPDF in the local QA environment).

For a native check, extract both ZIPs under a disposable directory and pass that directory to `python tools\verify_obs.py`. Use `OBS_ROOT` to select an isolated, internally matched Windows OBS installation. The edition passed on OBS 32.2.2: 16 scene graphs and 61 item positions and visibility states loaded without streaming or loading the owner's OBS profile. This is a library-level check, not a GUI import or a capture-device rehearsal.
