AQ-TLC Desktop v1.5 for Windows (64-bit)

1. Extract the whole ZIP before running the app.
2. Keep AQ-TLC-Desktop.exe and the _internal folder together.
3. Double-click AQ-TLC-Desktop.exe. The app opens in your default browser.
4. Close the executable's console window when you are finished.

The app runs locally on this computer. It does not need an internet connection
or a Python installation. Your working session is temporary; export reports
before closing the app. If the browser does not open, use the local address
printed in the console window.

This Windows package includes the AQ-TLC Desktop analysis backend and interface.
Shoulder sensitivity can propose overlapping peaks for review. When it is on,
Default asymmetry is checked and uses the original splitting calculation.
Uncheck it to set Maximum peak asymmetry (R) from 1 to 5 (starting at 1).
Split and Keep single choices, measured and fitted curves, and model-allocated
areas appear in the analysis and report views.
Area calibration integrates the smoothed signal before lane normalisation.
Relative percentages still use normalised areas. Recalculate earlier calibration
results before comparing measurements across versions.
The Lines tool grabs an existing boundary line only within 8 visible pixels,
including while zoomed in. Starting farther away draws a new line.
Rotating a plate in the app now samples lanes in the direction shown on screen.
Quarter turns no longer reverse peak positions or clip the rotated profile.
Cropping a rotated plate now keeps the selected source pixels.
Area Calibration now averages replicate standard areas at the same entered
amount. It assumes zero area means zero amount, fits a curve through that
assumed point and the measured standards, and uses the last two standards for
estimates above the measured range. The table and report explain the method.
Third-party licenses are in _internal/licenses.
