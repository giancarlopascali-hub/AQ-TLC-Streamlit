# AQ-TLC Desktop v1.4.2 for Windows (64-bit)

This portable release brings the online Desktop plate rotation correction to Windows.

- Lanes now sample the same plate pixels shown after in-app rotation. In particular, three 90° turns no longer reverse peak positions or clip the sampling region.
- Cropping a rotated plate keeps the selected image region, then rotates that crop without clipping it to the original photo bounds.
- The common lane width limit follows the corrected rotated sampling geometry.
- Camera orientation metadata is applied when an image loads. Check that lanes run vertically and the origin is below the solvent front before adding marks.
- All existing shoulder analysis, calibration, and boundary-line drawing behavior from v1.4.1 remains available.

Extract the entire `AQ-TLC-Desktop-v1.4.2-Windows-x64.zip` and run `AQ-TLC-Desktop.exe` with its `_internal` folder beside it. The app runs locally without Python or an internet connection. Export reports before closing the temporary analysis session.
