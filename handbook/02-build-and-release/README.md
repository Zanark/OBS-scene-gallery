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

**Predict.** Will publishing the ZIP configure a streamer's microphone? **Answer:** Not for Certz Desk or Game Night. KardboardCode Workshop carries over the creator's collection-level audio bindings: Desktop Audio is set to the default device, and Mic/Aux is set to one specific device ID. On any other PC, that ID doesn't exist, so OBS shows the mic as unavailable until you pick yours in Settings > Audio. Neither the gallery nor the preparation tool reads an OBS profile or sets a streaming key. [G2, G3, G5]

**Two pictures, two purposes.** The **Import state** shows the artwork and capture placeholders a first-time user gets. The **Twitch example** and **YouTube example** show how the scene reads when occupied, using drawn content and synthetic platform messages. The PDF embeds a still and links to both platform examples. None of the sample content is loaded by the shipped OBS collection. A clean layout can share one still across both modes: the choice of platform cannot change a scene that has no chat placement. [G2, G9]

**Two pages, two decisions.** The gallery entrance shows one card per collection: pick a pack first, then compare its individual scenes on its own page. Collection cards take their font families from the same catalogue used by the scene/widget build. Relative links work from both Pages and a local copy of `docs\index.html`. The ZIP, manual and preview URLs stay at their existing paths.

## Rebuild

On Windows, use a dedicated Python environment, install `requirements.txt`, and run `python tools\build.py` with the checked-in `Streaming\art` inputs. Use `--out` for an isolated candidate. Compare the candidate against the current gallery, check every download/preview and inspect the affected manuals before promoting the revised `docs` folder. Use `python tools\verify.py` for package, site and PDF checks (the PDF check also needs PyMuPDF in the local QA environment). Both preparation launchers get the pack's slug at build time, so neither guesses the import filename from a collection's display name. The chat snippets are copied into each ZIP after applying the pack's colors. Preparation never configures the Browser Source URL; an operator pastes that URL into OBS locally. [G8]

**Navigation-only rebuild:** Copy the current `docs` into the candidate directory, then run `python tools\build.py --gallery-only --out <candidate>`. This reuses the already-reviewed ZIPs, manual PDFs and scene images. Verify the candidate before promoting the site's changed files.

For a native check, extract the ZIPs under a disposable directory and pass that directory to `python tools\verify_obs.py`. Use `OBS_ROOT` to select an isolated, internally matched Windows OBS installation (`OBS_PACKS=gaming` limits the run to Game Night). Each collection gets its own libobs process so identical names in separate collections cannot collide. This checks types, filter counts, visibility, positions and Game Capture bounds without streaming or loading the owner's profile. This is a library-level check, not a GUI import or a capture-device rehearsal. See [chapter 03](../03-building-on-a-collection/README.md) for legacy fidelity.
