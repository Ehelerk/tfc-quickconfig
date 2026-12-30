# TFC QuickConfig

A browser-based Team Fortress Classic bind editor. Open `index.html` locally or publish it on GitHub Pages. No account, server, build step or third-party scripts are required to use the editor.

## Publish on GitHub Pages

1. Create a public GitHub repository, for example `tfc-quickconfig`.
2. Extract the site ZIP. Upload the contents to the repository root, with `index.html` directly beside this README. Commit to the main branch. The single index.html file is sufficient for hosting.
3. Open Settings > Pages. Under Build and deployment select Deploy from a branch. Choose main and / (root), then Save.
4. Once deployment finishes, use Visit site in the Pages settings. Share the site URL with players.

[GitHub Pages publishing guide](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

## Errorist Default

Select Errorist Default and confirm Load preset to load the bundled configuration for all nine classes. This clears added commands and restores the original controls, rates, sensitivity and FOV. Undo reverses the change in the current tab. The preset is a snapshot, independent of any local Steam installation.

## Customize

Use Primary and Secondary to assign two keys to one action. Select + Add for a second key, or click an assigned secondary and select Clear to remove just that binding. Jump starts with Space and Wheel Down and retains the repeated jump script. Under Combat, select Edit beneath Toggle zoom to set the normal and zoomed fields of view. Normal FOV also sets the starting default_fov. Both key slots use the same toggle.

Each class page lists its own named actions and descriptions above shared controls. Primary and secondary edits in the class section affect only that class. Expand Shared Controls to edit bindings across all classes. Each class starts with this section collapsed.

Pick a category or class, click a key, then press a new key or use the selector. Confirm the assignment or swap. Class overrides take priority. Shared edits apply across classes, including when made from a class view. A shared key change swaps those two keys across every class, including any class-only actions on the destination. Editing a class override affects that class alone. The editor blocks export if a class binding would newly hide a different shared action. Select a suggested key or reassign the conflicting action.

Choose any movement keys individually. The original auto-reload aliases follow the new keys. Expand the change summary to review all affected bindings before downloading. Errorist Default restores the original template.

Validation covers bindings and the known nested rebinds in the supplied template. It cannot inspect additional scripts, server restrictions or runtime changes outside the template. Temporary Spy and Alt shortcuts follow remapped number slots. Esc cancels capture. Use the selector for keys your browser intercepts.

Changes are stored locally when available. Undo reverses one change. Errorist Default restores the template. Export config downloads TFC-QuickConfig.zip with 34 files. This is a complete custom layout with auto-reload, bhop, class scripts, chat callouts and sensitivity 1.1. Check server rules before using scripts.

## Autoexec

Edit rate, cl_cmdrate, cl_updaterate and ex_interp in Network rates. The values are requests and the game or server may limit them. Normal FOV sets default_fov and the return value in Scripts.cfg. Zoom FOV changes the alternate value in Scripts.cfg. Both fields stay synchronized with Combat.

Each row has a reset control for Errorist Default. Use Undo to reverse edits. Errorist Default restores keys and Autoexec settings together. The live preview shows the exported Configurations/Autoexec.cfg. Custom commands run last and can override earlier values, so review them before playing. Avoid private data and untrusted commands. Changes remain in this browser until you install an export.

## Install the player export

Exit TFC. Back up your existing tfc folder outside the game. Extract TFC-QuickConfig.zip into Half-Life so tfc/Autoexec.cfg sits inside the existing tfc directory. Merge folders and replace matching files only after backing up. Restart TFC and select a class. This template runs unbindall, sets mouse, network and video options, and sends class messages on class load and class reload. The default F11 sends rq to public chat. To revert, restore the backed-up folder with the game closed.

## Maintain the site

Edit editor.html.in for the interface or template/tfc for configuration defaults. Run `python build.py` with Python 3.10+ and commit the rebuilt index.html. The build uses only the Python standard library. Review any new nested binds or class scripts before publishing. If changing action order or defaults, increment the storage key version in editor.html.in. Keep private configs and backups out of the repository.

## Browser tests

With Python 3.10+, Playwright for Python and Google Chrome installed, run `python test_editor.py`. The tests inspect downloaded ZIP contents without accessing your game installation.

## Importing controls
Choose Import config and select CFG or plain text files, or a ZIP of CFG files. Processing stays in the browser. Select settings groups and review swaps, class overrides and skipped lines. Apply once to merge into the current layout. Undo restores the previous layout before page reload.

Enhanced mappings translate stock commands to the template scripts. Disable this option to skip translations. Optional simple aliases resolve one direct command. Optional native binds and chat are appended to Autoexec > Additional commands and can override shared bindings. Review those lines before export. Class scripts and existing custom commands can change the final controls. Unknown scripts are never copied. Files are scanned in selection or ZIP directory order, with class scope inferred from class filenames. Exec references are not followed. Select referenced files too. This is a merge, not a full backup restore.

Limits are 16 MB selected, 128 config files, 4 MB decoded file bytes and 15,000 commands. ZIP entries must be stored or deflated and unencrypted. Run python build.py after editing import.js or editor.html.in. Run python test_import.py and python test_editor.py with Playwright and Chrome.
