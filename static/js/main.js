document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const preview = document.getElementById('preview');
    const prompt = document.getElementById('drop-zone-prompt');
    const btnPredict = document.getElementById('btn-predict');
    
    const placeholder = document.getElementById('placeholder');
    const loading = document.getElementById('loading');
    const resultCard = document.getElementById('result-card');

    // UI elements for results
    const resPlant = document.getElementById('res-plant-name');
    const resDisease = document.getElementById('res-disease');
    const resConfidence = document.getElementById('res-confidence');
    const resTreatment = document.getElementById('res-treatment');

    let selectedFile = null;

    // Trigger file input on click
    dropZone.addEventListener('click', () => fileInput.click());

    // Drag and Drop handlers
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('drag-over');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('drag-over');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('drag-over');
        if (e.dataTransfer.files.length) {
            handleFiles(e.dataTransfer.files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length) {
            handleFiles(e.target.files[0]);
        }
    });

    function handleFiles(file) {
        if (!file.type.startsWith('image/')) {
            alert('Please upload an image file.');
            return;
        }

        selectedFile = file;
        const reader = new FileReader();
        reader.onload = (e) => {
            preview.src = e.target.result;
            preview.style.display = 'block';
            prompt.style.display = 'none';
            btnPredict.disabled = false;
        };
        reader.readAsDataURL(file);
    }

    // Prediction handling
    btnPredict.addEventListener('click', async () => {
        if (!selectedFile) return;

        const formData = new FormData();
        formData.append('file', selectedFile);

        // UI Transition
        placeholder.style.display = 'none';
        resultCard.style.display = 'none';
        loading.style.display = 'block';
        btnPredict.disabled = true;

        try {
            const response = await fetch('/predict', {
                method: 'POST',
                body: formData
            });

            const data = await response.json();

            if (data.success) {
                // Fill data
                resPlant.textContent = data.plant;
                resDisease.textContent = data.disease;
                resConfidence.textContent = `${data.confidence}% Match`;
                resTreatment.textContent = data.treatment;

                // Show result
                loading.style.display = 'none';
                resultCard.style.display = 'block';
            } else {
                alert('Error: ' + (data.error || 'Unknown error occurred'));
                loading.style.display = 'none';
                placeholder.style.display = 'block';
                btnPredict.disabled = false;
            }
        } catch (error) {
            console.error('Fetch error:', error);
            alert('Failed to connect to the server.');
            loading.style.display = 'none';
            placeholder.style.display = 'block';
            btnPredict.disabled = false;
        }
    });
});
