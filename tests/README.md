# Run the tests

Use a fresh Python 3.14 virtual environment from the repository root.

```sh
python -m pip install homeassistant==2026.12.2 denonavr==1.3.3
python -m unittest discover -s tests
node --check custom_components/denon_controls/www/denon-controls.js
```

For the older compatibility target, use a separate environment with Home Assistant 2026.6.0 and denonavr 1.3.2. The integration test uses a temporary configuration, an in-memory receiver and loopback port 18143. It does not contact a physical AVR.
