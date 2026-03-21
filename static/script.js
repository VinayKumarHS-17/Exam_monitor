//////////////////////////////
// GLOBAL FLAGS
//////////////////////////////
let examSubmitted = false;
let cheatCount = 0;
let hiddenTime = null;

//////////////////////////////
// PAGE CHECK
//////////////////////////////
function isExamPage() {
    return document.getElementById("timer") !== null;
}

//////////////////////////////
// INIT
//////////////////////////////
window.onload = function () {

    // Restore answers (safe for all pages)
    document.querySelectorAll("input[type=radio]").forEach(input => {
        let saved = localStorage.getItem(input.name);
        if (saved === input.value) {
            input.checked = true;
            input.closest(".option-card")?.classList.add("option-selected");
        }
    });

    // Run ONLY on exam page
    if (isExamPage()) {
        startTimer();
        enableCheatDetection();
        enableSecurityControls();
    }
};

//////////////////////////////
// OPTION SELECT
//////////////////////////////
function selectOption(element, questionId, optionValue) {

    let options = document.querySelectorAll(`[onclick*="${questionId}"]`);
    options.forEach(opt => opt.classList.remove("option-selected"));

    element.classList.add("option-selected");

    let radio = element.querySelector("input");
    radio.checked = true;

    localStorage.setItem(questionId, optionValue);
}

//////////////////////////////
// TIMER (PERSISTENT)
//////////////////////////////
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

//////////////////////////////
// SUBMIT EXAM
//////////////////////////////
function submitExam() {
    if (examSubmitted) return;

    examSubmitted = true;
    disableCheatDetection();
    localStorage.clear();

    let form = document.querySelector("form");
    if (form) form.submit();
}

//////////////////////////////
// SAVE ANSWERS
//////////////////////////////
document.addEventListener("change", function (e) {
    if (e.target.type === "radio") {
        localStorage.setItem(e.target.name, e.target.value);
    }
});

//////////////////////////////
// ENABLE CHEAT DETECTION
//////////////////////////////
function enableCheatDetection() {

    document.addEventListener("visibilitychange", visibilityHandler);
    document.addEventListener("contextmenu", rightClickHandler);
    document.addEventListener("copy", copyHandler);
    document.addEventListener("paste", pasteHandler);
    window.addEventListener("beforeunload", refreshHandler);
    window.addEventListener("blur", blurHandler);
}

//////////////////////////////
// DISABLE CHEAT DETECTION
//////////////////////////////
function disableCheatDetection() {

    document.removeEventListener("visibilitychange", visibilityHandler);
    document.removeEventListener("contextmenu", rightClickHandler);
    document.removeEventListener("copy", copyHandler);
    document.removeEventListener("paste", pasteHandler);
    window.removeEventListener("beforeunload", refreshHandler);
    window.removeEventListener("blur", blurHandler);
}

//////////////////////////////
// CHEAT HANDLERS
//////////////////////////////

// Tab switch detection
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

// Window blur (strong detection)
function blurHandler() {
    if (!examSubmitted) {
        logCheat("Window Focus Lost");
    }
}

// Right click block
function rightClickHandler(e) {
    if (examSubmitted) return;
    e.preventDefault();
    logCheat("Right Click");
}

// Copy block
function copyHandler(e) {
    if (examSubmitted) return;
    e.preventDefault();
}

// Paste block
function pasteHandler(e) {
    if (examSubmitted) return;
    e.preventDefault();
}

// Refresh / close warning
function refreshHandler(e) {
    if (!examSubmitted) {
        e.preventDefault();
        e.returnValue = "Are you sure you want to leave?";
        logCheat("Page Refresh");
    }
}


//////////////////////////////
// GET CSRF TOKEN FROM COOKIE
//////////////////////////////
function getCSRFToken() {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        document.cookie.split(';').forEach(cookie => {
            let c = cookie.trim();
            if (c.startsWith('csrftoken=')) {
                cookieValue = decodeURIComponent(c.substring('csrftoken='.length));
            }
        });
    }
    return cookieValue;
}


//////////////////////////////
// LOG CHEATING EVENT
//////////////////////////////
function logCheat(eventName) {

    if (examSubmitted) return;

    const csrftoken = getCSRFToken();  // ✅ Get CSRF token from cookie

    fetch("/cheat/", {
        method: "POST",
        headers: {
            "X-CSRFToken": csrftoken,                  // Use cookie token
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
            warning.innerHTML = `⚠️ Warning: ${cheatCount} / 2 cheating attempts`;
        }

        if (cheatCount >= 2) {
            alert("Cheating limit exceeded! Exam submitted.");
            submitExam();
        }
    })
    .catch(err => console.error("Error logging cheat:", err));
}



//////////////////////////////
// SECURITY CONTROLS (FULLSCREEN + BACK BLOCK)
//////////////////////////////
function enableSecurityControls() {

    // Fullscreen lock
    let elem = document.documentElement;
    if (elem.requestFullscreen) {
        elem.requestFullscreen();
    }

    // Exit fullscreen detection
    document.addEventListener("fullscreenchange", function () {
        if (!document.fullscreenElement && !examSubmitted) {
            alert("You exited fullscreen! Exam submitted.");
            submitExam();
        }
    });

    // Back button block
    history.pushState(null, null, location.href);
    window.onpopstate = function () {
        history.go(1);
    };
}


