# CHANGELOG

<!-- version list -->

## v1.11.11 (2026-12-30)

### Bug Fixes

- Keep the closing quote visible when a quoted password is hidden
  ([`8e4d782`](https://github.com/brencon/clipsy/commit/8e4d782ebe41c97603f8a4572338232646e6eae8))

- Save screenshot-sized images and say when an image is too large
  ([`2f9fe05`](https://github.com/brencon/clipsy/commit/2f9fe0580ce860953c8575f1c3b3ccd983c63276))

### Continuous Integration

- Add a manual publish run for a tagged release and narrow job permissions
  ([`acf54c0`](https://github.com/brencon/clipsy/commit/acf54c0219b66ad2d2b321ce4f0bcb672d034c4a))

- Pin GitHub Actions to commit SHAs with version comments
  ([`af0a0dc`](https://github.com/brencon/clipsy/commit/af0a0dc375683610bab011946267d06d0d05ece2))

### Documentation

- Note the manual Release run for a release that failed after tagging
  ([`100f6ea`](https://github.com/brencon/clipsy/commit/100f6ea3ce92682bbcb16d95844cbccf34696d9d))

### Testing

- Cover the word boundary on short password labels (bypass=, OAuth:)
  ([`d39d721`](https://github.com/brencon/clipsy/commit/d39d72184f08a8904faba0acb57006097219735b))


## v1.11.10 (2026-12-30)

### Bug Fixes

- Keep a file and a text copy of its path as separate entries
  ([`650ce11`](https://github.com/brencon/clipsy/commit/650ce1118d6cf114f54b94164baf1c19633f92ba))

- Remember the Auto-Paste menu choice across restarts
  ([`ceb4f50`](https://github.com/brencon/clipsy/commit/ceb4f50ce8ab9297bdc7f6e1835166cc0f3c9c22))

### Documentation

- The Auto-Paste menu choice is remembered and overrides CLIPSY_AUTO_PASTE
  ([`e0b92fa`](https://github.com/brencon/clipsy/commit/e0b92faa479a422b08cdafc04647224b47309218))


## v1.11.9 (2026-12-30)

### Bug Fixes

- Save a Finder file copy as a file, not as its name
  ([`df632b5`](https://github.com/brencon/clipsy/commit/df632b5876341eb5f5c36fa902c8e974ab7ee336))

### Documentation

- Note that files paste back as files and cards need a valid checksum to be masked
  ([`8fef09e`](https://github.com/brencon/clipsy/commit/8fef09e29eeff7282ac0c31c45281567d3c78f8d))

- Record fix bundling, enforced coverage and pinned-entry rules in CLAUDE.md
  ([`a70292b`](https://github.com/brencon/clipsy/commit/a70292b054af9ffa596a99ad7dc83d1c75a40ed3))

### Testing

- Close suite gaps, require 100% coverage, stop release on a failed push
  ([`ab1cd25`](https://github.com/brencon/clipsy/commit/ab1cd25e715fd8a7fbe6aeb6b9b476939416a1ad))


## v1.11.8 (2026-12-29)

### Bug Fixes

- Hide only Luhn-valid numbers as credit cards
  ([`757848c`](https://github.com/brencon/clipsy/commit/757848ca433e9c207dd2b6d0a7f2f39404284b1a))

- Install the login item for the running clipsy, not a PATH lookup
  ([`4c36465`](https://github.com/brencon/clipsy/commit/4c36465b2abb371ec7b1bba8f0d5d79507fee5a1))

- Report a loaded but stopped login item in clipsy status
  ([`5ecf469`](https://github.com/brencon/clipsy/commit/5ecf469d09f8206e39071d5449fcd9b3491a1410))

- Stop treating prose after a label as a password
  ([`1812fff`](https://github.com/brencon/clipsy/commit/1812fff0552315f170b196a4c46090799b8664e0))


## v1.11.7 (2026-12-29)

### Bug Fixes

- Keep pinned entries when clearing history
  ([`af98dcc`](https://github.com/brencon/clipsy/commit/af98dcc0e7c2a164b1cde9e9b5df44b184362133))

- Paste file entries back as files
  ([`1b0cec0`](https://github.com/brencon/clipsy/commit/1b0cec022aad92e559032d878c43470e1a786788))

- Paste stored TIFF images back as TIFF
  ([`2aba031`](https://github.com/brencon/clipsy/commit/2aba031385fa6533f2eb08eb514642990bffd1d9))

### Continuous Integration

- Tell an unreachable GitHub API apart from a failed release check
  ([`d4e90d5`](https://github.com/brencon/clipsy/commit/d4e90d5bd956c6423e05ee236e3f3d84e9760b8c))


## v1.11.6 (2026-12-29)

### Bug Fixes

- Keep the full menu count when a pinned entry is recent
  ([`b8f0b74`](https://github.com/brencon/clipsy/commit/b8f0b74cac5dcad6e1ad194636df434a50970deb))


## v1.11.5 (2026-12-29)

### Bug Fixes

- Point clipsy status at the real install command
  ([`7e174a4`](https://github.com/brencon/clipsy/commit/7e174a400ae6f39ddc7686fe3cc8cf831fba9c15))

### Chores

- Remove template .env.example
  ([`ccb563b`](https://github.com/brencon/clipsy/commit/ccb563b1df2b83d0a3dae0dcac90385e6047cc4e))


## v1.11.4 (2026-12-24)

### Bug Fixes

- Pass shell settings to the login item when installing
  ([`d08c46e`](https://github.com/brencon/clipsy/commit/d08c46e36083938df27a151323609108ce2c5868))

### Chores

- Remove placeholder echo hooks from Claude Code settings
  ([`a687897`](https://github.com/brencon/clipsy/commit/a687897820185fc6e6d5ce3549f9ff6566172060))

### Documentation

- Note that environment overrides apply only to clipsy run
  ([`e3dd516`](https://github.com/brencon/clipsy/commit/e3dd5164cd926a26d442ed99000416bb35b4b115))


## v1.11.3 (2026-12-24)

### Bug Fixes

- Re-check sensitive data when an entry is copied again
  ([`9449286`](https://github.com/brencon/clipsy/commit/944928617951dd1d31920a3f62cfee39e775adf7))

### Refactoring

- Cache Accessibility state, share pasteboard write, thumbnail path and schema migration
  ([`e553b99`](https://github.com/brencon/clipsy/commit/e553b991d0496d4fb031856b21d528d70a5ee44b))

- Remove unused helpers, name AppKit constants, log thumbnail and paste failures
  ([`27759de`](https://github.com/brencon/clipsy/commit/27759de8ef279f52ba39e3f1e6c9a492a21179e1))

### Testing

- Run the suite as a background-only process
  ([`69ceb2d`](https://github.com/brencon/clipsy/commit/69ceb2d03e657d7c3fae20b64cc929a84e65bd7d))


## v1.11.2 (2026-12-24)

### Bug Fixes

- Stop treating every 9-digit number as a Social Security number
  ([`394b715`](https://github.com/brencon/clipsy/commit/394b71554d6af6318f00580f47536f4ed4893b8d))


## v1.11.1 (2026-12-24)

### Bug Fixes

- Run as a menu bar app without a Dock icon
  ([`34fae8e`](https://github.com/brencon/clipsy/commit/34fae8e5d224bcc8ad0f3b84d2e9383372f336a0))

### Documentation

- Replace the notifications gotcha with the menu bar flash
  ([`1c236b7`](https://github.com/brencon/clipsy/commit/1c236b73b2340803612855dc788119a0ec4842df))


## v1.11.0 (2026-12-24)

### Chores

- Add read-only release and upgrade check scripts
  ([`52ee87f`](https://github.com/brencon/clipsy/commit/52ee87f7fb33e60254614ffd6583fca25d7e172b))

- Address ShellCheck notes in the check scripts
  ([`960174b`](https://github.com/brencon/clipsy/commit/960174b354aa6bf67f30d5c0928faac630d6a23f))

- Remove legacy LaunchAgent shell scripts
  ([`bd630cf`](https://github.com/brencon/clipsy/commit/bd630cfbcc424e83f3ed1e72568ac7cd4a20fa00))

### Continuous Integration

- Fetch PyPI's index fresh on each formula resolve attempt
  ([`7b3d2e6`](https://github.com/brencon/clipsy/commit/7b3d2e60eb0357e0d6661fa51cbac18d468aabc8))

- Lint shell scripts with ShellCheck
  ([`7098f27`](https://github.com/brencon/clipsy/commit/7098f27afc874b7863ba4e3640600f1783f9c885))

### Documentation

- Add an Upgrading section to the README
  ([`983ee3e`](https://github.com/brencon/clipsy/commit/983ee3eade3f27ec514da449890b43cd37e6e3d5))

- Describe menu bar confirmations in the README
  ([`dc62d71`](https://github.com/brencon/clipsy/commit/dc62d71d825174d981211fd4dfe59a72380cd44b))

- Document logging, Python 3.14, test isolation and releases in README
  ([`ba1810e`](https://github.com/brencon/clipsy/commit/ba1810e875a989b4945e1035873f5662b85540d3))

- Use plain punctuation in place of long dashes in the README
  ([`3469822`](https://github.com/brencon/clipsy/commit/346982209cacaeda9d425c1434ec0487faf76a0a))

### Features

- Show confirmations in the menu bar instead of notifications
  ([`7aca244`](https://github.com/brencon/clipsy/commit/7aca244e16b19bfd84e3b4d8cf710c0c92d08e51))


## v1.10.4 (2026-12-22)

### Bug Fixes

- Pick up Accessibility permission changes while running
  ([`21274c5`](https://github.com/brencon/clipsy/commit/21274c5831b1e942f644d3453a1990405b4c5280))

### Continuous Integration

- Retry the formula's pip resolve while PyPI's index catches up
  ([`07f4aa0`](https://github.com/brencon/clipsy/commit/07f4aa09df12329c01f2656cf8ac172a77280ff8))


## v1.10.3 (2026-12-22)

### Bug Fixes

- Tell the user when auto-paste lacks Accessibility permission
  ([`aa2ee53`](https://github.com/brencon/clipsy/commit/aa2ee53e74670bc8bdc4b6986a573022b1a587cc))

### Documentation

- Note that Accessibility changes may need an admin session
  ([`25ffed4`](https://github.com/brencon/clipsy/commit/25ffed4a537b37212ead89b640663065916cd6f9))


## v1.10.2 (2026-12-22)

### Bug Fixes

- Log when a signal stops clipsy
  ([`3abfded`](https://github.com/brencon/clipsy/commit/3abfded808be0544245078117c346e10d0b80608))


## v1.10.1 (2026-12-22)

### Bug Fixes

- Log startup, shutdown and quit sender; stop duplicate log lines
  ([`5b2f28c`](https://github.com/brencon/clipsy/commit/5b2f28cd3ae9687ae8c869eb479cdbb5126be428))

### Build System

- Declare pyobjc-framework-Cocoa, SPDX license, Python 3.14 classifier
  ([`bcf2da4`](https://github.com/brencon/clipsy/commit/bcf2da453d377acdcd4448036d508b66b3e4b522))

### Chores

- Remove project-template leftovers
  ([`bd34fcd`](https://github.com/brencon/clipsy/commit/bd34fcd1fcf1081639c66a0b1efd2e6a40c20baa))

- Remove the unused Claude Code review workflow example
  ([`3b92329`](https://github.com/brencon/clipsy/commit/3b92329fd2b2931c0746606bd0e5eddbdf3171cc))

### Continuous Integration

- Bump actions/checkout and codecov-action to v7
  ([`fbc8a95`](https://github.com/brencon/clipsy/commit/fbc8a95737858f1d3329213e434723818813100b))

- Detect a new release from semantic-release, not pyproject.toml edits
  ([`34ddef8`](https://github.com/brencon/clipsy/commit/34ddef820206c04dd1d0efd18c63d3dd551e9980))

- Regenerate Homebrew formula resources on release
  ([`6b15712`](https://github.com/brencon/clipsy/commit/6b1571228323d550761705b86d1472a2557f8d01))

- Test on Python 3.10 through 3.14
  ([`240965f`](https://github.com/brencon/clipsy/commit/240965fc224d33d6f5a079e7f0749842919827d6))

- Treat warnings as errors in the test suite
  ([`d36b376`](https://github.com/brencon/clipsy/commit/d36b37648ae2e71fb6596a396a54930de668ae7a))

- Use actions/checkout@v7 in the update-homebrew job
  ([`3713f19`](https://github.com/brencon/clipsy/commit/3713f19e7101c71b735e558e52f2503012808112))

### Documentation

- Generate CHANGELOG.md from releases and keep it updated
  ([`0d45ebd`](https://github.com/brencon/clipsy/commit/0d45ebd76038ae0a541d91275b1f9402d1d0fdbe))

- Refresh CLAUDE.md for current layout, dev run and release flow
  ([`656c230`](https://github.com/brencon/clipsy/commit/656c230edc785607b327e7389555a48d3b9c521d))

### Testing

- Restore StorageManager.close after the quit test
  ([`39134c0`](https://github.com/brencon/clipsy/commit/39134c0fa4e13e11189ebfe06d6c7a2333dbeeb6))

- Stop the suite from touching the real LaunchAgent
  ([`56b063d`](https://github.com/brencon/clipsy/commit/56b063de226229f955fff1d69c218157a16ab848))


## v1.10.0 (2026-02-09)

### Chores

- Add codecov.yml configuration
  ([`171db8e`](https://github.com/brencon/clipsy/commit/171db8e179392570a5acee32169b6860ba328646))

- Add dependabot.yml configuration
  ([`b54482c`](https://github.com/brencon/clipsy/commit/b54482ca5673fc36d479f0239d8ae5dbb58027ac))

- Trigger release workflow
  ([`a6f6871`](https://github.com/brencon/clipsy/commit/a6f6871baf30a78411e4b3983fd1a1480eb4abc6))

- **deps**: Bump actions/checkout from 4 to 6
  ([`9773ccb`](https://github.com/brencon/clipsy/commit/9773ccbe205d8171da45e650983c0bad005ebf6b))

- **deps**: Bump actions/setup-python from 5 to 6
  ([`3e826ff`](https://github.com/brencon/clipsy/commit/3e826fffd36c15ded2352c86a867d767fcc8ea20))

### Features

- **auto-paste**: Simulate Cmd+V after copying from menu
  ([`78b6f2b`](https://github.com/brencon/clipsy/commit/78b6f2be912c46ee7bd5d17ffdfa2bd60c97578e))

### Testing

- Achieve 100% coverage for app.py
  ([`07e4693`](https://github.com/brencon/clipsy/commit/07e4693d77260a6fceeaffdc446ba1d9015d19dc))

- Increase app.py coverage from 16% to 81%
  ([`347256e`](https://github.com/brencon/clipsy/commit/347256e55fffa01cb4ae500f91dc365358ec9884))


## v1.9.1 (2026-02-05)

### Bug Fixes

- **test**: Mock FileHandler and StreamHandler in TestRunApp
  ([`843d6ea`](https://github.com/brencon/clipsy/commit/843d6eafb2face7d393e7765ee7915552157954b))

### Documentation

- Add Clear Pinned option to menu diagram
  ([`8c2dbad`](https://github.com/brencon/clipsy/commit/8c2dbadb744a644cb6b219c64af40f16e6a57a76))

### Testing

- Achieve 100% coverage for __main__.py
  ([`1227eb2`](https://github.com/brencon/clipsy/commit/1227eb23659e49030a09d5649567057f91e72fee))


## v1.9.0 (2026-02-05)

### Continuous Integration

- Auto-update Homebrew formula on release, add monitor coverage tests
  ([`c1a7098`](https://github.com/brencon/clipsy/commit/c1a7098dc4db546b2577c9b296c11d37d828341f))

### Documentation

- Document RTF preservation and configurable menu size in README
  ([`e3e4a83`](https://github.com/brencon/clipsy/commit/e3e4a830ca357b593cf508dad5fd253e681f2f31))

### Features

- Add Clear Pinned option to pinned submenu
  ([`c66dee9`](https://github.com/brencon/clipsy/commit/c66dee98cba13aad1d17d9a742e1c5155391482c))

- Add pinned entries with submenu UI
  ([`85e3bcc`](https://github.com/brencon/clipsy/commit/85e3bcc4721a07db61659ffa08c8f66a39854066))

### Testing

- Bring utils.py to 100% code coverage
  ([`eccb8bb`](https://github.com/brencon/clipsy/commit/eccb8bb1074339afbd4865b6a51dd0e55d1cb095))


## v1.8.0 (2026-02-05)

### Documentation

- Add Homebrew tap install option to README
  ([`952066d`](https://github.com/brencon/clipsy/commit/952066dc769795fe6a7a0affb407638fe89b56db))

### Features

- Preserve RTF/HTML formatting and configurable menu size
  ([`64a03b6`](https://github.com/brencon/clipsy/commit/64a03b6dd763ff66b3594f9e87ba05747aeee2af))

### Refactoring

- DRY file cleanup, split monitor methods, add CLI tests
  ([`d8cc5cb`](https://github.com/brencon/clipsy/commit/d8cc5cb57558c3efb5bdd0b4312e71e79e92b1ed))


## v1.7.1 (2026-02-05)

### Bug Fixes

- LaunchAgent should run 'clipsy run' not 'clipsy'
  ([`f8c3fd1`](https://github.com/brencon/clipsy/commit/f8c3fd1202b933c4648893a95b22f0a9291b3b44))


## v1.7.0 (2026-02-05)

### Features

- Make clipsy default to install mode
  ([`6590007`](https://github.com/brencon/clipsy/commit/6590007eebdc00f6565878e908985a27d6785d42))


## v1.6.0 (2026-02-05)

### Features

- Add install/uninstall/status CLI commands
  ([`1f386d9`](https://github.com/brencon/clipsy/commit/1f386d96187367e12f4c77902e2d564aae186aab))


## v1.5.0 (2026-02-05)

### Code Style

- Add separator above Support Clipsy menu item
  ([`174c037`](https://github.com/brencon/clipsy/commit/174c0377eeace7db195cc85c81091853730f124e))

### Documentation

- Clarify /refactor scope - no new tests, structure only
  ([`55b30db`](https://github.com/brencon/clipsy/commit/55b30db553b2c5311f4b49de627d2aced7b5ec68))

- Fix /refactor to include test coverage improvement
  ([`df31515`](https://github.com/brencon/clipsy/commit/df31515424dcc54c8fa1a2b4e3b5b081aadae75b))

### Features

- Add PyPI publishing support
  ([`b5aecb0`](https://github.com/brencon/clipsy/commit/b5aecb04f7d44710dac1a63496eb2e3c786442e2))

### Refactoring

- Extract duplicate menu item creation, move imports to top
  ([`1e69200`](https://github.com/brencon/clipsy/commit/1e692003a2c3e61ed12aa799c7034da621c37972))

### Testing

- Improve coverage for monitor.py and redact.py
  ([`40f6c4b`](https://github.com/brencon/clipsy/commit/40f6c4bc01f8c872080fefa549f67c84899e9602))


## v1.4.0 (2026-02-05)

### Documentation

- Add sensitive data masking feature to README
  ([`f28b857`](https://github.com/brencon/clipsy/commit/f28b857141c1d43b9407e9d58623040e6b3adf40))

### Features

- Add Support Clipsy menu item linking to GitHub Sponsors
  ([`f374abe`](https://github.com/brencon/clipsy/commit/f374abef4f855a7e70aee77361e8a22a71d6c72a))


## v1.3.0 (2026-02-04)

### Documentation

- Add image thumbnail feature to README
  ([`a97f067`](https://github.com/brencon/clipsy/commit/a97f067038274d9cd1900755b34ea89845f6603c))

### Features

- Auto-detect and mask sensitive data in clipboard entries
  ([`7d4defd`](https://github.com/brencon/clipsy/commit/7d4defdfb534ccd740d0d127dcc579ad3bcf10ae))

### Testing

- Improve code coverage from 57% to 66%
  ([`0efa7a9`](https://github.com/brencon/clipsy/commit/0efa7a9e9f35e82aea605ef8c611e5f6ad7d50d7))


## v1.2.0 (2026-02-04)

### Bug Fixes

- Ensure thumbnails display for all images
  ([`9cd1647`](https://github.com/brencon/clipsy/commit/9cd16472838bd46e8dffecb8c0d0cfa6f8e74206))

### Code Style

- Increase thumbnail display size to 24x24
  ([`015116a`](https://github.com/brencon/clipsy/commit/015116a09014c4ac14f7a23b0cd2f009f2f003fe))

- Increase thumbnail display size to 32x32
  ([`2a13ca1`](https://github.com/brencon/clipsy/commit/2a13ca1715d7101a0d1592c31139a13cda4da52f))

### Continuous Integration

- Add Codecov token and dynamic coverage badge
  ([`f20bdc1`](https://github.com/brencon/clipsy/commit/f20bdc127a7802b87b41526c7b2b4d4838e20144))

### Documentation

- Add coverage badge back to README
  ([`a8e0750`](https://github.com/brencon/clipsy/commit/a8e0750ec01e22d6143adacf33470e3622741743))

- Update README icon and menu item count
  ([`33d4aa2`](https://github.com/brencon/clipsy/commit/33d4aa24c7796bbadc76868eac275505f01ee20c))

### Features

- Add thumbnail previews for images in clipboard menu
  ([`e753ade`](https://github.com/brencon/clipsy/commit/e753adecefe12343c7c90f8a6c76b0207bf6cffa))

### Testing

- Extract shared fixture and improve coverage
  ([`b1e240f`](https://github.com/brencon/clipsy/commit/b1e240f1dfe21490028c808efb6798935ce51230))


## v1.1.2 (2026-02-04)

### Bug Fixes

- Remove template test files and simplify release workflow
  ([`291de4e`](https://github.com/brencon/clipsy/commit/291de4eca50d5d24fb4938a381479ce9d7abdd11))


## v1.1.1 (2026-02-04)

### Bug Fixes

- Reduce menu display count from 25 to 10 items
  ([`5a5155f`](https://github.com/brencon/clipsy/commit/5a5155f13c0389acfe76df7d2d246333f161f398))


## v1.1.0 (2026-02-04)

### Chores

- Add version bump script
  ([`cb8dbe3`](https://github.com/brencon/clipsy/commit/cb8dbe349253caa55b2f5d46e13a02545045fc99))

### Continuous Integration

- Add automated semantic release and CI workflows
  ([`5689d2e`](https://github.com/brencon/clipsy/commit/5689d2e7e53084ad10e3c37a92f2a6d54ef25bd5))

### Features

- Change menu bar icon to scissors emoji
  ([`da5db39`](https://github.com/brencon/clipsy/commit/da5db39cd21dc72989c888c401b4b3db5f5d2daa))


## v1.0.1 (2026-02-04)

### Bug Fixes

- Move re-copied item to top of history list
  ([`c86c8f4`](https://github.com/brencon/clipsy/commit/c86c8f452f39e757856d363f5c5fa412c1325d2e))

### Chores

- Bump version to 1.0.1
  ([`c95cb19`](https://github.com/brencon/clipsy/commit/c95cb19faec7b2fcfdf5fa722a42589118115434))


## v1.0.0 (2026-02-04)

- Initial Release
