const form = document.querySelector("#generator-form");
const taskInput = document.querySelector("#task");
const characterCount = document.querySelector("#character-count");
const generateButton = document.querySelector("#generate-button");
const message = document.querySelector("#message");
const result = document.querySelector("#result");
const generatedCode = document.querySelector("#generated-code");
const explanation = document.querySelector("#explanation");
const resultLanguage = document.querySelector("#result-language");
const copyButton = document.querySelector("#copy-button");
const downloadButton = document.querySelector("#download-button");

const languageNames = {
  python: "Python",
  javascript: "JavaScript",
  typescript: "TypeScript",
  java: "Java",
  c: "C",
  cpp: "C++",
  csharp: "C#",
  go: "Go",
  rust: "Rust",
  html_css: "HTML + CSS",
};

taskInput.addEventListener("input", () => {
  characterCount.textContent = taskInput.value.length;
});

document.querySelectorAll(".example-chip").forEach((button) => {
  button.addEventListener("click", () => {
    taskInput.value = button.dataset.prompt;
    characterCount.textContent = taskInput.value.length;
    taskInput.focus();
  });
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  message.hidden = true;
  result.hidden = true;

  const task = taskInput.value.trim();
  if (task.length < 10) {
    showError("Please describe your idea in at least 10 characters.");
    taskInput.focus();
    return;
  }
  if (task.length > 2000) {
    showError("Keep your description under 2000 characters.");
    taskInput.focus();
    return;
  }

  generateButton.disabled = true;
  generateButton.querySelector(".button-label").textContent = "Creating your code…";

  try {
    const response = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        task,
        language: document.querySelector("#language").value,
        difficulty: document.querySelector("#difficulty").value,
      }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Something went wrong. Please try again.");
    }

    generatedCode.textContent = data.code;
    explanation.textContent = data.explanation;
    resultLanguage.textContent = languageNames[document.querySelector("#language").value];
    copyButton.innerHTML = "▢ <span>Copy code</span>";
    result.hidden = false;
    result.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (error) {
    showError(error.message || "Could not connect to the app. Please try again.");
  } finally {
    generateButton.disabled = false;
    generateButton.querySelector(".button-label").textContent = "Generate my code";
  }
});

copyButton.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(generatedCode.textContent);
    copyButton.innerHTML = "✓ <span>Copied!</span>";
  } catch {
    showError("Clipboard access was blocked. Select the code and copy it manually.");
  }
});

downloadButton.addEventListener("click", () => {
  const language = document.querySelector("#language").value;
  const extensions = {
    python: "py", javascript: "js", typescript: "ts", java: "java",
    c: "c", cpp: "cpp", csharp: "cs", go: "go", rust: "rs", html_css: "html",
  };
  const blob = new Blob([generatedCode.textContent], { type: "text/plain;charset=utf-8" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `generated-code.${extensions[language]}`;
  document.body.append(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(link.href);
});

function showError(text) {
  message.textContent = text;
  message.hidden = false;
}
