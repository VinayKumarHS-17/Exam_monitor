////////////////////////////////////////////////////
// GLOBAL FLAGS
////////////////////////////////////////////////////
let examSubmitted = false;
let cheatCount = 0;
let hiddenTime = null;

////////////////////////////////////////////////////
// PAGE DETECTORS
////////////////////////////////////////////////////
function isExamPage() {
    return document.getElementById("timer") !== null;
}

function isVerifyPage() {
    return document.getElementById("otp-input") !== null;
}

////////////////////////////////////////////////////
// INIT (SAFE FOR ALL PAGES)
////////////////////////////////////////////////////
window.onload = function () {

    console.log("JS LOADED ✅");

    restoreAnswers();

    if (isExamPage()) {
        startTimer();
        enableCheatDetection();
        enableSecurityControls();
    }
};

////////////////////////////////////////////////////
// RESTORE ANSWERS (SAFE)
////////////////////////////////////////////////////
function restoreAnswers() {

    document.querySelectorAll("input[type=radio]").forEach(input => {

        let saved = localStorage.getItem(input.name);

        if (saved === input.value) {

            input.checked = true;

            let parent = input.closest(".option-card");
            if (parent) {
                parent.classList.add("option-selected");
            }
        }
    });
}

////////////////////////////////////////////////////
// OPTION SELECT (FIXED)
////////////////////////////////////////////////////
function selectOption(element, questionId, optionValue) {

    let options = document.querySelectorAll(`[data-question="${questionId}"]`);
    options.forEach(opt => opt.classList.remove("option-selected"));

    element.classList.add("option-selected");

    let radio = element.querySelector("input[type='radio']");
    if (radio) {
        radio.checked = true;
        radio.dispatchEvent(new Event("change"));
    }

    localStorage.setItem(questionId, optionValue);
}

////////////////////////////////////////////////////
// SAVE ANSWERS
////////////////////////////////////////////////////
document.addEventListener("change", function (e) {
    if (e.target.type === "radio") {
        localStorage.setItem(e.target.name, e.target.value);
    }
});

////////////////////////////////////////////////////
// TIMER (SAFE)
////////////////////////////////////////////////////
function startTimer() {

    if (!localStorage.getItem("time")) {
        localStorage.setItem("time", 30 * 60);
    }

    let totalTime = parseInt(localStorage.getItem("time"));

    let interval = setInterval(function () {

        if (examSubmitted) {
            clearInterval(interval);
            return;
        }

        let minutes = Math.floor(totalTime / 60);
        let seconds = totalTime % 60;

        seconds = seconds < 10 ? "0" + seconds : seconds;

        let timer = document.getElementById("timer");
        if (timer) {
            timer.innerHTML = "Time: " + minutes + ":" + seconds;
        }

        totalTime--;
        localStorage.setItem("time", totalTime);

        if (totalTime <= 0) {
            clearInterval(interval);
            alert("⏰ Time Over! Submitting exam...");
            submitExam();
        }

    }, 1000);
}

////////////////////////////////////////////////////
// SUBMIT EXAM (SAFE)
////////////////////////////////////////////////////
function submitExam() {

    if (examSubmitted) return;

    examSubmitted = true;

    disableCheatDetection();

    localStorage.removeItem("time");

    let form = document.querySelector("form");

    if (!form) {
        console.error("❌ Form not found");
        return;
    }

    form.submit();
}

////////////////////////////////////////////////////
// CHEAT DETECTION
////////////////////////////////////////////////////
function enableCheatDetection() {

    document.addEventListener("visibilitychange", visibilityHandler);
    document.addEventListener("contextmenu", rightClickHandler);
    document.addEventListener("copy", copyHandler);
    document.addEventListener("paste", pasteHandler);
    window.addEventListener("beforeunload", refreshHandler);
    window.addEventListener("blur", blurHandler);
}

function disableCheatDetection() {

    document.removeEventListener("visibilitychange", visibilityHandler);
    document.removeEventListener("contextmenu", rightClickHandler);
    document.removeEventListener("copy", copyHandler);
    document.removeEventListener("paste", pasteHandler);
    window.removeEventListener("beforeunload", refreshHandler);
    window.removeEventListener("blur", blurHandler);
}

////////////////////////////////////////////////////
// CHEAT HANDLERS
////////////////////////////////////////////////////
function visibilityHandler() {

    if (examSubmitted) return;

    if (document.hidden) {
        hiddenTime = Date.now();
    } else {
        let timeAway = (Date.now() - hiddenTime) / 1000;

        if (timeAway > 3) {
            logCheat("Tab Switch");
        }
    }
}

function blurHandler() {
    if (!examSubmitted) {
        logCheat("Window Focus Lost");
    }
}

function rightClickHandler(e) {
    if (examSubmitted) return;
    e.preventDefault();
    logCheat("Right Click");
}

function copyHandler(e) {
    if (examSubmitted) return;
    e.preventDefault();
}

function pasteHandler(e) {
    if (examSubmitted) return;
    e.preventDefault();
}

function refreshHandler(e) {
    if (!examSubmitted) {
        e.preventDefault();
        e.returnValue = "Are you sure?";
        logCheat("Page Refresh");
    }
}

////////////////////////////////////////////////////
// CSRF TOKEN
////////////////////////////////////////////////////
function getCSRFToken() {

    let cookieValue = null;

    if (document.cookie) {
        document.cookie.split(';').forEach(cookie => {

            let c = cookie.trim();

            if (c.startsWith('csrftoken=')) {
                cookieValue = decodeURIComponent(c.substring(10));
            }
        });
    }

    return cookieValue;
}

////////////////////////////////////////////////////
// LOG CHEAT
////////////////////////////////////////////////////
function logCheat(eventName) {

    if (examSubmitted) return;

    const csrftoken = getCSRFToken();

    fetch("/cheat/", {
        method: "POST",
        headers: {
            "X-CSRFToken": csrftoken,
            "Content-Type": "application/x-www-form-urlencoded"
        },
        body: new URLSearchParams({
            event: eventName
        })
    })
    .then(res => res.json())
    .then(data => {

        cheatCount = data.count;

        let warning = document.getElementById("cheat-warning");

        if (warning) {
            warning.style.display = "block";
            warning.innerHTML = `⚠️ Warning: ${cheatCount} / 2`;
        }

        if (cheatCount >= 2) {
            alert("❌ Cheating detected! Submitting...");
            submitExam();
        }

    })
    .catch(err => console.error("Cheat log error:", err));
}

////////////////////////////////////////////////////
// SECURITY CONTROLS (SAFE VERSION)
////////////////////////////////////////////////////
function enableSecurityControls() {

    // Fullscreen ONLY after click (safe)
    document.addEventListener("click", enableFSOnce);
    
    function enableFSOnce() {
        let elem = document.documentElement;

        if (elem.requestFullscreen) {
            elem.requestFullscreen().catch(() => {});
        }

        document.removeEventListener("click", enableFSOnce);
    }

    // Exit fullscreen detection
    document.addEventListener("fullscreenchange", function () {

        if (!document.fullscreenElement && !examSubmitted) {
            alert("Exited fullscreen! Exam submitted.");
            submitExam();
        }
    });

    // Back button block
    history.pushState(null, null, location.href);
    window.onpopstate = function () {
        history.go(1);
    };
}
