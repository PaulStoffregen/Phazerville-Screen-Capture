# Phazerville Screen Capture

Use with Ornament & Crime modular synth running [Phazerville](https://github.com/djphazer/O_C-Phazerville) 1.7 or later.  Teensy 3.2, Teensy 4.0 and Teensy 4.1 based O_C are supported.

Just connect by USB and you will see your Ornament & Crime display shown on your computer.

![image](https://github.com/user-attachments/assets/dcfbf99d-994a-40c4-9383-07f9ed7f8565)

## Building on macOS

The build script requires Python 3, Git, CMake, and the Xcode Command Line Tools.
Python 3 is included with current macOS releases. Install the Xcode Command Line
Tools:

```sh
xcode-select --install
```

With [Homebrew](https://brew.sh/) installed, install Git and CMake:

```sh
brew install git cmake
```

Homebrew installation instructions are at [brew.sh](https://brew.sh/). If you prefer not to use Homebrew, installers and installation instructions are available from [CMake](https://cmake.org/download/) and [Git](https://git-scm.com/downloads).

Then run the build script from the project directory:

```sh
python3 scripts/build_macos.py
```

The script downloads wxWidgets v3.2.12, builds and installs it under the ignored
`.build/macos/` directory, then builds the app with wxWidgets statically linked.
The resulting `.app` does not require the wxWidgets build or libraries to remain
installed. It is not signed or notarized.

The default target architecture is the current Mac's architecture. To select a
different supported architecture or limit build parallelism:

```sh
python3 scripts/build_macos.py --arch arm64 --jobs 2
```

For a manual Make build, set `WXCONFIG` to a static wxWidgets `wx-config`:

```sh
make OS=MACOS WXCONFIG=/path/to/wx-config WXCONFIG_ARGS=--static=yes
```

The macOS Make target runs `pjrcmacsigntool` and copies the app to `macair:`
by default. Set `MACOS_SIGN_DEPLOY=0` to skip those author-specific steps; the
Python build helper does this automatically.
