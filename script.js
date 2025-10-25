const API_BASE_URL = "http://localhost:8000";

const textInput = document.getElementById("textInput");
const iconCountInput = document.getElementById("iconCount");
const verbositySelect = document.getElementById("verbositySelect");
const reasoningSelect = document.getElementById("reasoningSelect");
const detectBtn = document.getElementById("detectBtn");
const detectStatus = document.getElementById("detectStatus");
const conceptList = document.getElementById("conceptList");
const generateSelectedBtn = document.getElementById("generateSelectedBtn");
const iconsContainer = document.getElementById("iconsContainer");
const iconStatus = document.getElementById("iconStatus");

let currentConcepts = [];

detectBtn.addEventListener("click", async () => {
    await detectIcons();
});

generateSelectedBtn.addEventListener("click", async () => {
    const concepts = Array.from(
        conceptList.querySelectorAll("input[type='checkbox']:checked")
    ).map((checkbox) => checkbox.value);

    if (concepts.length === 0) {
        iconStatus.textContent = "Selecciona al menos un concepto para generar iconos.";
        return;
    }

    await generateIcons(concepts);
});

function updateGenerateSelectedState() {
    const hasSelection = conceptList.querySelector("input[type='checkbox']:checked");
    generateSelectedBtn.disabled = !hasSelection;
}

function setDetectLoading(isLoading) {
    detectBtn.disabled = isLoading;
    detectBtn.textContent = isLoading ? "Detectando..." : "Detectar iconos";
}

function setGenerateLoading(isLoading, button) {
    button.disabled = isLoading;
    button.textContent = isLoading ? "Generando..." : "Generar icono";
}

async function detectIcons() {
    const text = textInput.value.trim();
    const iconCount = iconCountInput.value ? Number(iconCountInput.value) : null;
    const verbosity = verbositySelect ? verbositySelect.value : "";
    const reasoningEffort = reasoningSelect ? reasoningSelect.value : "";

    if (!text) {
        detectStatus.textContent = "Introduce un texto antes de solicitar sugerencias.";
        return;
    }

    detectStatus.textContent = "";
    setDetectLoading(true);

    try {
        const response = await fetch(`${API_BASE_URL}/detect-icons`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(
                (() => {
                    const payload = { text };
                    if (iconCount !== null && !Number.isNaN(iconCount)) {
                        payload.icon_count = iconCount;
                    }
                    if (verbosity) {
                        payload.verbosity = verbosity;
                    }
                    if (reasoningEffort) {
                        payload.reasoning_effort = reasoningEffort;
                    }
                    return payload;
                })()
            ),
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            const message = errorData.detail || "Ocurrio un error al detectar iconos.";
            throw new Error(message);
        }

        const data = await response.json();
        currentConcepts = Array.isArray(data.concepts) ? data.concepts : [];
        renderConcepts(currentConcepts);

        detectStatus.textContent = `Se sugirieron ${currentConcepts.length} conceptos. Selecciona cuales deseas convertir en iconos.`;
    } catch (error) {
        detectStatus.textContent = error.message;
        conceptList.innerHTML = "";
        currentConcepts = [];
    } finally {
        setDetectLoading(false);
    }
}

function renderConcepts(concepts) {
    conceptList.innerHTML = "";
    iconsContainer.innerHTML = "";
    iconStatus.textContent = "";

    concepts.forEach((concept) => {
        const listItem = document.createElement("li");

        const conceptInfo = document.createElement("div");
        conceptInfo.className = "concept-info";

        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.value = concept;
        checkbox.id = `concept-${concept.replace(/\s+/g, "-").toLowerCase()}`;
        checkbox.addEventListener("change", updateGenerateSelectedState);

        const label = document.createElement("label");
        label.setAttribute("for", checkbox.id);
        label.textContent = concept;

        conceptInfo.appendChild(checkbox);
        conceptInfo.appendChild(label);

        const button = document.createElement("button");
        button.type = "button";
        button.textContent = "Generar icono";
        button.addEventListener("click", async () => {
            await generateIcons([concept], button);
        });

        listItem.appendChild(conceptInfo);
        listItem.appendChild(button);
        conceptList.appendChild(listItem);
    });

    updateGenerateSelectedState();
}

async function generateIcons(concepts, sourceButton = generateSelectedBtn) {
    if (!Array.isArray(concepts) || concepts.length === 0) {
        iconStatus.textContent = "No hay conceptos seleccionados para generar.";
        return;
    }

    iconStatus.textContent = "";
    setGenerateLoading(true, sourceButton);

    try {
        const response = await fetch(`${API_BASE_URL}/generate-icons`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({ concepts }),
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            const message = errorData.detail || "Ocurrio un error al generar iconos.";
            throw new Error(message);
        }

        const data = await response.json();
        if (!Array.isArray(data.icons)) {
            throw new Error("Respuesta inesperada del servidor.");
        }

        displayIcons(data.icons);
        iconStatus.textContent = `Se generaron ${data.icons.length} icono(s).`;
    } catch (error) {
        iconStatus.textContent = error.message;
    } finally {
        setGenerateLoading(false, sourceButton);
        updateGenerateSelectedState();
    }
}

function displayIcons(icons) {
    icons.forEach((icon) => {
        const card = document.createElement("div");
        card.className = "icon-card";

        const img = document.createElement("img");
        img.src = `${API_BASE_URL}${icon.url}`;
        img.alt = `Icono para ${icon.concept}`;

        const caption = document.createElement("div");
        caption.textContent = icon.concept;

        const downloadLink = document.createElement("a");
        downloadLink.href = `${API_BASE_URL}${icon.url}`;
        downloadLink.textContent = "Descargar";
        downloadLink.setAttribute("download", icon.file_name);

        card.appendChild(img);
        card.appendChild(caption);
        card.appendChild(downloadLink);

        iconsContainer.appendChild(card);
    });
}
