let captcha;

function generateCaptcha() {
    const chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
    captcha = "";
    for (let i = 0; i < 6; i++) {
        captcha += chars.charAt(Math.floor(Math.random() * chars.length));
    }
    document.getElementById("captchaText").innerText = captcha;
}

function validateLogin() {
    const userCaptcha = document.getElementById("captchaInput").value;
    const errorText = document.getElementById("captchaError");
    const email = document.querySelector('input[type="email"]').value;

    if (userCaptcha !== captcha) {
        errorText.innerText = "Invalid Captcha! Try again.";
        generateCaptcha();
        return false;
    }

    errorText.innerText = "";

    // Save user info in localStorage
    localStorage.setItem("username", email); // you can store actual name if you have
    window.location.href = "index.html"; // redirect to home
    return false;
}

window.onload = generateCaptcha;
