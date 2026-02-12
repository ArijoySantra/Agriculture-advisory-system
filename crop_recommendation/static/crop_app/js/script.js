// LOGIN FUNCTION
function loginUser(event) {
    event.preventDefault();   // stop form refresh
    alert("Login Successful!");
    window.location.href = "index.html"; // redirect
}

// REGISTER FUNCTION
function registerUser(event) {
    event.preventDefault();   // stop form refresh
    alert("Registration Successful!");
    window.location.href = "login.html"; // redirect to login
}

