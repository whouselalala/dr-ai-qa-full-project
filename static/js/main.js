const loginCard = document.getElementById("loginCard");
const appArea = document.getElementById("appArea");
const loginBtn = document.getElementById("loginBtn");
const logoutBtn = document.getElementById("logoutBtn");
const loginMsg = document.getElementById("loginMsg");
const askBtn = document.getElementById("askBtn");
const questionInput = document.getElementById("questionInput");
const chatBox = document.getElementById("chatBox");
const explainBtn = document.getElementById("explainBtn");
const reportBtn = document.getElementById("reportBtn");

function setLoggedIn(isLoggedIn) {
  if (isLoggedIn) {
    loginCard.classList.add("hidden");
    appArea.classList.remove("hidden");
    logoutBtn.classList.remove("hidden");
  } else {
    loginCard.classList.remove("hidden");
    appArea.classList.add("hidden");
    logoutBtn.classList.add("hidden");
  }
}

function getPatientInfo() {
  return {
    name: document.getElementById("patientName").value.trim(),
    gender: document.getElementById("patientGender").value,
    age: document.getElementById("patientAge").value,
    exam_id: document.getElementById("examId").value.trim()
  };
}

function getSegmentationResult() {
  return {
    EX: { detected: document.getElementById("EX").checked, color: "red" },
    HE: { detected: document.getElementById("HE").checked, color: "green" },
    MA: { detected: document.getElementById("MA").checked, color: "white" },
    SE: { detected: document.getElementById("SE").checked, color: "yellow" }
  };
}

function addBubble(role, text) {
  const div = document.createElement("div");
  div.className = `bubble ${role}`;
  div.textContent = text;
  chatBox.appendChild(div);
  chatBox.scrollTop = chatBox.scrollHeight;
}

async function postJson(url, data) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data)
  });
  const json = await res.json();
  if (!res.ok || json.success === false) {
    throw new Error(json.message || "请求失败");
  }
  return json;
}

loginBtn.addEventListener("click", async () => {
  loginMsg.textContent = "";
  try {
    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value.trim();
    await postJson("/api/login", { username, password });
    localStorage.setItem("dr_qa_login", "1");
    setLoggedIn(true);
  } catch (err) {
    loginMsg.textContent = err.message;
  }
});

logoutBtn.addEventListener("click", () => {
  localStorage.removeItem("dr_qa_login");
  setLoggedIn(false);
});

async function askQuestion(question) {
  const q = question.trim();
  if (!q) return;
  addBubble("user", q);
  questionInput.value = "";
  try {
    const json = await postJson("/api/ask", {
      question: q,
      patient_info: getPatientInfo(),
      segmentation_result: getSegmentationResult()
    });
    addBubble("assistant", json.data.answer);
  } catch (err) {
    addBubble("assistant", "请求失败：" + err.message);
  }
}

askBtn.addEventListener("click", () => askQuestion(questionInput.value));
questionInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") askQuestion(questionInput.value);
});

document.querySelectorAll(".quick").forEach(btn => {
  btn.addEventListener("click", () => askQuestion(btn.textContent));
});

explainBtn.addEventListener("click", async () => {
  try {
    const json = await postJson("/api/explain-result", {
      patient_info: getPatientInfo(),
      segmentation_result: getSegmentationResult()
    });
    addBubble("assistant", json.data.explanation);
  } catch (err) {
    addBubble("assistant", "解释失败：" + err.message);
  }
});

reportBtn.addEventListener("click", async () => {
  try {
    const json = await postJson("/api/generate-report", {
      patient_info: getPatientInfo(),
      segmentation_result: getSegmentationResult()
    });
    addBubble("assistant", "报告文本已生成：\n\n" + json.data.report_text);
  } catch (err) {
    addBubble("assistant", "报告生成失败：" + err.message);
  }
});

setLoggedIn(localStorage.getItem("dr_qa_login") === "1");
