// // ============================================================
// // api.js — Public Speaking Coach · Centralized API Layer
// // ============================================================

// const API_BASE = "http://127.0.0.1:8000/api";

// // ── Helpers ──────────────────────────────────────────────────
// function getToken() {
//   return localStorage.getItem("access_token");
// }

// function authHeaders() {
//   return {
//     "Content-Type": "application/json",
//     Authorization: `Bearer ${getToken()}`,
//   };
// }

// async function handleResponse(res) {
//   const data = await res.json().catch(() => ({}));
//   if (!res.ok) {
//     throw new Error(data.detail || `Error ${res.status}`);
//   }
//   return data;
// }

// // ── Auth ─────────────────────────────────────────────────────
// const Auth = {
//   async register(name, email, password) {
//     const res = await fetch(`${API_BASE}/auth/register`, {
//       method: "POST",
//       headers: { "Content-Type": "application/json" },
//       body: JSON.stringify({ name, email, password }),
//     });
//     return handleResponse(res);
//   },

//   async login(email, password) {
//     const res = await fetch(`${API_BASE}/auth/login`, {
//       method: "POST",
//       headers: { "Content-Type": "application/json" },
//       body: JSON.stringify({ email, password }),
//     });
//     const data = await handleResponse(res);
//     localStorage.setItem("token", data.access_token);
//     localStorage.setItem("user", JSON.stringify(data.user));
//     return data;
//   },

//   logout() {
//     localStorage.removeItem("token");
//     localStorage.removeItem("user");
//     window.location.href = "/login";
//   },

//   async getMe() {
//     const res = await fetch(`${API_BASE}/auth/me`, {
//       headers: authHeaders(),
//     });
//     return handleResponse(res);
//   },

//   isLoggedIn() {
//     return !!getToken();
//   },

//   getUser() {
//     const u = localStorage.getItem("user");
//     return u ? JSON.parse(u) : null;
//   },
// };

// // ── Analysis ─────────────────────────────────────────────────
// const Analysis = {
//   async uploadVideo(file, onProgress) {
//     const formData = new FormData();
//     formData.append("file", file);

//     return new Promise((resolve, reject) => {
//       const xhr = new XMLHttpRequest();
//       xhr.open("POST", `${API_BASE}/analysis/analyze`);
//       xhr.setRequestHeader("Authorization", `Bearer ${getToken()}`);

//       xhr.upload.addEventListener("progress", (e) => {
//         if (e.lengthComputable && onProgress) {
//           onProgress(Math.round((e.loaded / e.total) * 100));
//         }
//       });

//       xhr.onload = () => {
//         const data = JSON.parse(xhr.responseText);
//         if (xhr.status >= 200 && xhr.status < 300) resolve(data);
//         else reject(new Error(data.detail || "Upload failed"));
//       };

//       xhr.onerror = () => reject(new Error("Network error"));
//       xhr.send(formData);
//     });
//   },

//   async getResults(sessionId) {
//     const res = await fetch(`${API_BASE}/analysis/results/${sessionId}`, {
//       headers: authHeaders(),
//     });
//     return handleResponse(res);
//   },

//   async pollResults(sessionId, onUpdate, intervalMs = 3000, maxAttempts = 40) {
//     let attempts = 0;
//     return new Promise((resolve, reject) => {
//       const poll = async () => {
//         try {
//           attempts++;
//           const data = await Analysis.getResults(sessionId);
//           onUpdate && onUpdate(data);

//           if (data.status === "completed") {
//             resolve(data);
//           } else if (data.status === "error") {
//             reject(new Error(data.error || "Analysis failed"));
//           } else if (attempts >= maxAttempts) {
//             reject(new Error("Analysis timed out"));
//           } else {
//             setTimeout(poll, intervalMs);
//           }
//         } catch (err) {
//           reject(err);
//         }
//       };
//       poll();
//     });
//   },
// };

// // ── Auth Guard (call on protected pages) ─────────────────────
// function requireAuth() {
//   if (!Auth.isLoggedIn()) {
//     window.location.href = "/login";
//     return false;
//   }
//   return true;
// }

// // ── Populate user info in nav ─────────────────────────────────
// function populateNav() {
//   const user = Auth.getUser();
//   if (!user) return;
//   const nameEl = document.getElementById("nav-username");
//   const avatarEl = document.getElementById("nav-avatar");
//   if (nameEl) nameEl.textContent = user.name || user.email;
//   if (avatarEl) avatarEl.textContent = (user.name || user.email)[0].toUpperCase();
// }