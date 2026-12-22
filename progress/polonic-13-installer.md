# Task 13: installer, extra desktops

Status: page, config, job and tests written; checking.
Facts: Calamares 3.3.5 treats a Python exception in a job as a failed install (src/libcalamares/PythonJob.cpp), so the job contains all of them. packagechooserq removes the storage key when nothing is chosen.
Task 14 must provide /usr/share/ciorba/desktops/<id>/{packages.list,*.deb}, /etc/ciorba/edition and rewrite `var current = "bors"` in branding/ciorba/Desktops.js.
Untested: QML, real apt, real install.
