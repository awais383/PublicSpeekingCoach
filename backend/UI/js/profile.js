async function loadProfile() {
    const token = localStorage.getItem("token");

    const res = await fetch("http://127.0.0.1:8000/me", {
        headers: { Authorization: `Bearer ${token}` }
    });

    const user = await res.json();

    document.getElementById("profileName").innerText = user.username;
    document.getElementById("profileEmail").innerText = user.email;
}

loadProfile();