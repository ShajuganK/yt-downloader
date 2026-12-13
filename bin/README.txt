Optional: put deno.exe here before running build_exe.bat.

Download "deno-x86_64-pc-windows-msvc.zip" from https://github.com/denoland/deno/releases/latest,
extract deno.exe and place it in this folder (bin\deno.exe).

It is then bundled inside the app, so people who install your app do NOT need to install Deno themselves.
The app also uses bin\deno.exe when you run it from source (python main.py).
