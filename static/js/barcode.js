let codeReader;
let activeDeviceId = null;

function openScanner() {
    const modal = document.getElementById("scannerModal");
    const video = document.getElementById("scannerVideo");

    modal.classList.remove("hidden");

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        alert("Camera not supported on this device/browser");
        closeScanner();
        return;
    }

    if (!codeReader) {
        // SAME namespace as your original working code
        codeReader = new ZXing.BrowserMultiFormatReader();
    }

    codeReader
        .listVideoInputDevices()
        .then(videoInputDevices => {
            if (!videoInputDevices || !videoInputDevices.length) {
                alert("No camera found");
                closeScanner();
                return;
            }

            // Prefer back / environment camera when possible
            let selectedDeviceId = videoInputDevices[0].deviceId;
            const backCam = videoInputDevices.find(d =>
                /back|rear|environment/i.test(d.label || "")
            );
            if (backCam) {
                selectedDeviceId = backCam.deviceId;
            }
            activeDeviceId = selectedDeviceId;

            startDecode(video);
        })
        .catch(err => {
            console.error("listVideoInputDevices error:", err);
            alert("Camera access failed");
            closeScanner();
        });
}

function startDecode(videoElement) {
    // Use EXACTLY the signature ZXing’s docs show:
    // decodeFromVideoDevice(deviceId, videoElement, callback)
    codeReader.decodeFromVideoDevice(
        activeDeviceId,
        videoElement,
        (result, err) => {
            if (result) {
                document.getElementById("isbn_no").value = result.text;
                closeScanner();
            }

            // ZXing emits NotFound a lot; safe to ignore
            if (err && !(err instanceof ZXing.NotFoundException)) {
                console.error("decode error:", err);
            }
        }
    );
}

function closeScanner() {
    const modal = document.getElementById("scannerModal");
    modal.classList.add("hidden");

    if (codeReader) {
        try {
            codeReader.reset(); // stops camera stream internally
        } catch (e) {
            console.warn("Error resetting codeReader:", e);
        }
    }
}
