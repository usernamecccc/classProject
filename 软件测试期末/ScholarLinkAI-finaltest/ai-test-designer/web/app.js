const sourceTypeEl = document.getElementById("source_type");
const fileGroupEl = document.getElementById("file-group");
const manualGroupEl = document.getElementById("manual-group");
const outputEl = document.getElementById("output");
const previewBtn = document.getElementById("preview-btn");
const runBtn = document.getElementById("run-btn");

function updateInputMode() {
  const mode = sourceTypeEl.value;
  const useFile = mode === "csv" || mode === "text";
  fileGroupEl.classList.toggle("hidden", !useFile);
  manualGroupEl.classList.toggle("hidden", useFile);
}

async function submitForm(endpoint) {
  const form = new FormData();
  const sourceType = sourceTypeEl.value;
  form.append("source_type", sourceType);
  form.append("base_url", document.getElementById("base_url").value);
  form.append("llm_model", document.getElementById("llm_model").value);

  if (sourceType === "csv" || sourceType === "text") {
    const fileInput = document.getElementById("file");
    if (!fileInput.files.length) {
      throw new Error("请先选择文件");
    }
    form.append("file", fileInput.files[0]);
  } else {
    const manualText = document.getElementById("manual_text").value;
    if (!manualText.trim()) {
      throw new Error("请输入需求文本");
    }
    form.append("manual_text", manualText);
  }

  const response = await fetch(endpoint, { method: "POST", body: form });
  const data = await response.json();
  if (!response.ok || !data.ok) {
    throw new Error(data.error || `请求失败: ${response.status}`);
  }
  return data;
}

async function handlePreview() {
  outputEl.textContent = "预览中...";
  try {
    const data = await submitForm("/api/input/preview");
    outputEl.textContent = JSON.stringify(data.input_package, null, 2);
  } catch (error) {
    outputEl.textContent = String(error.message || error);
  }
}

async function handleRun() {
  outputEl.textContent = "运行中...";
  try {
    const data = await submitForm("/api/input/run");
    outputEl.textContent = JSON.stringify(data, null, 2);
  } catch (error) {
    outputEl.textContent = String(error.message || error);
  }
}

sourceTypeEl.addEventListener("change", updateInputMode);
previewBtn.addEventListener("click", handlePreview);
runBtn.addEventListener("click", handleRun);
updateInputMode();
