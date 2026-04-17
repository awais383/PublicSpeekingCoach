// Global variables
let currentSessionId = null;
let currentUser = null;
let authToken = null;
const BACKEND_URL = 'http://localhost:8000';

// DOM Elements
// DOM Elements
const authSection = document.getElementById('authSection');
const appSection = document.getElementById('appSection');
const uploadSection = document.getElementById('uploadSection');
const loadingSection = document.getElementById('loadingSection');
const resultsSection = document.getElementById('resultsSection');
const errorSection = document.getElementById('errorSection');
const historySection = document.getElementById('historySection');
const sessionDetailSection = document.getElementById('sessionDetailSection');
document.getElementById('registerForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const formData = new FormData();
    formData.append('fullName', document.getElementById('registerFullName').value);
    formData.append('username', document.getElementById('registerUsername').value);
    formData.append('email', document.getElementById('registerEmail').value);
    formData.append('password', document.getElementById('registerPassword').value);

    const profilePic = document.getElementById('registerProfilePic').files[0];
    if (profilePic) formData.append('profilePic', profilePic);

    const res = await fetch('http://localhost:8000/register', {
        method: 'POST',
        body: formData
    });

    if (res.ok) {
        showNotification('Account created successfully!', 'success');
        showLoginForm();
    } else {
        showNotification('Registration failed. Try again.', 'error');
    }
});

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 Public Speaking Coach Initialized');
    checkAuthenticationStatus();
    setupEventListeners();
});

function checkAuthenticationStatus() {
    const savedToken = localStorage.getItem('authToken');
    const savedUser = localStorage.getItem('currentUser');
    
    if (savedToken && savedUser) {
        authToken = savedToken;
        currentUser = JSON.parse(savedUser);
        showApp();
        loadSessionHistory();
    } else {
        showAuth();
    }
}
const registerProfilePicInput = document.getElementById('registerProfilePic');
const profilePreview = document.getElementById('profilePreview');
const profilePreviewImg = document.getElementById('profilePreviewImg');

registerProfilePicInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = (event) => {
            profilePreviewImg.src = event.target.result;
            profilePreview.classList.remove('hidden');
        };
        reader.readAsDataURL(file);
    }
});

function setupEventListeners() {
    // Auth form submissions
    document.getElementById('loginForm').addEventListener('submit', handleLogin);
    document.getElementById('registerForm').addEventListener('submit', handleRegister);
    
    // Navigation
    document.getElementById('showRegister').addEventListener('click', showRegisterForm);
    document.getElementById('showLogin').addEventListener('click', showLoginForm);
    document.getElementById('logoutBtn').addEventListener('click', handleLogout);
    document.getElementById('historyBtn').addEventListener('click', showHistory);
    document.getElementById('newAnalysisBtn').addEventListener('click', showNewAnalysis);
    
    // File upload
    document.getElementById('videoFile').addEventListener('change', handleFileSelect);
    
    // Drag and drop
    const uploadArea = document.getElementById('uploadArea');
    uploadArea.addEventListener('dragover', handleDragOver);
    uploadArea.addEventListener('dragleave', handleDragLeave);
    uploadArea.addEventListener('drop', handleDrop);
    setupProfileUpload();
}

function setupProfileUpload() {
    const profilePicFile = document.getElementById('profilePicFile');
    const profilePreview = document.getElementById('profilePreview');
    const profilePreviewImg = document.getElementById('profilePreviewImg');
    const uploadProfileBtn = document.getElementById('uploadProfileBtn');

    // Handle file selection for profile picture
    profilePicFile.addEventListener('change', function(event) {
        const file = event.target.files[0];
        
        if (file) {
            // Check if file is an image
            if (!file.type.startsWith('image/')) {
                showNotification('Please select an image file (JPEG, PNG, etc.)', 'error');
                return;
            }

            // Check file size (max 5MB)
            if (file.size > 5 * 1024 * 1024) {
                showNotification('Image size must be less than 5MB', 'error');
                return;
            }

            // Create a FileReader to read the image
            const reader = new FileReader();
            
            reader.onload = function(e) {
                // Set the preview image source
                profilePreviewImg.src = e.target.result;
                
                // Show the preview and upload button
                profilePreview.classList.remove('hidden');
                uploadProfileBtn.classList.remove('hidden');
            };
            
            // Read the image file as data URL
            reader.readAsDataURL(file);
        }
    });

    // Handle upload button click
    uploadProfileBtn.addEventListener('click', function() {
        const file = profilePicFile.files[0];
        if (file) {
            uploadProfilePicture(file);
        } else {
            showNotification('Please select a profile picture first', 'error');
        }
    });
}

// Function to handle profile picture upload to backend
async function uploadProfilePicture(file) {
    showLoadingState('Uploading profile picture...');
    
    try {
        const formData = new FormData();
        formData.append('profile_picture', file);

        const response = await fetch(`${BACKEND_URL}/auth/upload-profile-picture`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${authToken}`
            },
            body: formData
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Upload failed');
        }

        const data = await response.json();
        
        // Update current user data with new profile picture
        if (data.user) {
            currentUser = data.user;
            localStorage.setItem('currentUser', JSON.stringify(currentUser));
        }
        
        showNotification('Profile picture updated successfully!', 'success');
        
        // Hide upload button after successful upload
        document.getElementById('uploadProfileBtn').classList.add('hidden');
        
    } catch (error) {
        console.error('Profile upload error:', error);
        showNotification('Failed to upload profile picture: ' + error.message, 'error');
    }
}

function updateProfilePictureDisplay() {
    // If you have a profile picture displayed elsewhere in the app, update it here
    const profilePictures = document.querySelectorAll('.user-profile-picture');
    profilePictures.forEach(img => {
        if (currentUser?.profile_picture_url) {
            img.src = `${BACKEND_URL}${currentUser.profile_picture_url}`;
        }
    });
}
// Authentication functions
async function handleLogin(e) {
    e.preventDefault();
    const email = document.getElementById('loginEmail').value;
    const password = document.getElementById('loginPassword').value;
    
    showLoadingState('Logging in...');
    
    try {
        const response = await fetch(`${BACKEND_URL}/auth/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ email, password })
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Login failed');
        }
        
        const data = await response.json();
        authToken = data.access_token;
        currentUser = data.user;
        
        // Save to localStorage
        localStorage.setItem('authToken', authToken);
        localStorage.setItem('currentUser', JSON.stringify(currentUser));
        
        showApp();
        loadSessionHistory();
        showNotification('Login successful!', 'success');
        
    } catch (error) {
        showNotification(error.message, 'error');
    }
}

async function handleRegister(e) {
    e.preventDefault();
    const email = document.getElementById('registerEmail').value;
    const username = document.getElementById('registerUsername').value;
    const fullName = document.getElementById('registerFullName').value;
    const password = document.getElementById('registerPassword').value;
    
    showLoadingState('Creating account...');
    
    try {
        // Step 1: Register
        const response = await fetch(`${BACKEND_URL}/auth/register`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ email, username, full_name: fullName, password })
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Registration failed');
        }
        
        showNotification('Account created successfully!', 'success');
        
        // Step 2: Wait a bit for the database to commit
        await new Promise(resolve => setTimeout(resolve, 500));
        
        // Step 3: Auto-login
        const loginResponse = await fetch(`${BACKEND_URL}/auth/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ email, password })
        });
        
        if (!loginResponse.ok) {
            const errorData = await loginResponse.json();
            console.error('Auto-login error:', errorData);
            throw new Error('Please login manually with your new account.');
        }
        
        const loginData = await loginResponse.json();
        authToken = loginData.access_token;
        currentUser = loginData.user;
        
        // Save to localStorage
        localStorage.setItem('authToken', authToken);
        localStorage.setItem('currentUser', JSON.stringify(currentUser));
        
        // Show app
        showApp();
        loadSessionHistory();
        showNotification('Welcome to Public Speaking Coach!', 'success');
        
    } catch (error) {
        console.error('Registration/Login error:', error);
        showNotification(error.message, 'error');
        
        // If there was any error, show login form
        setTimeout(() => {
            showLoginForm();
        }, 2000);
    }
}

function handleLogout() {
    authToken = null;
    currentUser = null;
    localStorage.removeItem('authToken');
    localStorage.removeItem('currentUser');
    showAuth();
    showNotification('Logged out successfully', 'success');
}

// UI Navigation functions
function showAuth() {
    hideAllSections();
    authSection.style.display = 'block';
    showLoginForm();
}

function showApp() {
    hideAllSections();
    appSection.style.display = 'block';
    document.getElementById('userWelcome').textContent = `Welcome, ${currentUser.full_name || currentUser.username}!`;
    
    // Display profile picture if available
    if (currentUser?.profile_picture_url) {
        const profilePreview = document.getElementById('profilePreview');
        const profilePreviewImg = document.getElementById('profilePreviewImg');
        profilePreviewImg.src = `${BACKEND_URL}${currentUser.profile_picture_url}`;
        profilePreview.classList.remove('hidden');
    }
    
    showNewAnalysis();
}

function showLoginForm() {
    document.getElementById('loginFormContainer').style.display = 'block';
    document.getElementById('registerFormContainer').style.display = 'none';
    clearAuthForms();
}

function showRegisterForm() {
    document.getElementById('loginFormContainer').style.display = 'none';
    document.getElementById('registerFormContainer').style.display = 'block';
    clearAuthForms();
}

function showNewAnalysis() {
    hideAppSections();
    uploadSection.style.display = 'block';
    document.getElementById('currentView').textContent = 'New Analysis';
}

function showHistory() {
    hideAppSections();
    historySection.style.display = 'block';
    document.getElementById('currentView').textContent = 'History';
    loadSessionHistory();
}

function showSessionDetail(sessionId) {
    hideAppSections();
    sessionDetailSection.style.display = 'block';
    document.getElementById('currentView').textContent = 'Session Details';
    loadSessionDetail(sessionId);
}

function hideAllSections() {
    authSection.style.display = 'none';
    appSection.style.display = 'none';
}

function hideAppSections() {
    uploadSection.style.display = 'none';
    loadingSection.style.display = 'none';
    resultsSection.style.display = 'none';
    errorSection.style.display = 'none';
    historySection.style.display = 'none';
    sessionDetailSection.style.display = 'none';
}

// File upload and analysis functions
function handleDragOver(e) {
    e.preventDefault();
    document.getElementById('uploadArea').classList.add('border-blue-400', 'bg-blue-50');
}

function handleDragLeave(e) {
    e.preventDefault();
    document.getElementById('uploadArea').classList.remove('border-blue-400', 'bg-blue-50');
}

function handleDrop(e) {
    e.preventDefault();
    document.getElementById('uploadArea').classList.remove('border-blue-400', 'bg-blue-50');
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFileUpload(files[0]);
    }
}

function handleFileSelect(e) {
    const files = e.target.files;
    if (files.length > 0) {
        handleFileUpload(files[0]);
    }
}

async function handleFileUpload(file) {
    console.log('🎬 Starting file upload process...');
    
    // Validate file type and size
    if (!file.type.startsWith('video/')) {
        showError('Please upload a video file (MP4, MOV, AVI)');
        return;
    }

    if (file.size > 50 * 1024 * 1024) {
        showError('File size must be less than 50MB');
        return;
    }

    console.log('✅ File validation passed');
    showLoading();
    
    try {
        const formData = new FormData();
        formData.append('file', file);
        
        const response = await fetch(`${BACKEND_URL}/analyze`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${authToken}`
            },
            body: formData
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || `Upload failed: ${response.status}`);
        }

        const data = await response.json();
        console.log('✅ Upload successful:', data);
        
        if (data.session_id) {
            currentSessionId = data.session_id;
            document.getElementById('sessionId').textContent = `Session: ${currentSessionId}`;
            pollForResults(currentSessionId);
        } else {
            throw new Error('No session ID received');
        }
        
    } catch (error) {
        console.error('❌ Upload failed:', error);
        showError('Upload failed: ' + error.message);
    }
}

async function pollForResults(sessionId) {
    const maxAttempts = 30;
    let attempts = 0;

    const checkResults = async () => {
        try {
            attempts++;
            console.log(`📡 Polling attempt ${attempts}/${maxAttempts}`);
            
            const response = await fetch(`${BACKEND_URL}/results/${sessionId}`, {
                headers: {
                    'Authorization': `Bearer ${authToken}`
                }
            });
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            
            const data = await response.json();
            console.log('📊 Poll response:', data);
            
            if (data.status === 'completed') {
                console.log('🎉 Analysis completed!');
                showResults(data.results);
            } else if (data.status === 'error') {
                console.error('❌ Analysis error:', data.error);
                showError(data.error || 'Analysis failed on the server');
            } else if (data.status === 'processing') {
                console.log('⏳ Still processing...');
                
                if (attempts < maxAttempts) {
                    setTimeout(checkResults, 2000);
                } else {
                    showError('⏰ Analysis timeout: Process took too long. Please try again.');
                }
            }
        } catch (error) {
            console.error('❌ Polling error:', error);
            if (attempts < maxAttempts) {
                setTimeout(checkResults, 2000);
            } else {
                showError('🔌 Connection lost during analysis. Please try again.');
            }
        }
    };
    
    checkResults();
}

function showResults(results) {
    console.log('🎯 Displaying results:', results);
    hideAppSections();
    resultsSection.style.display = 'block';
    
    resultsSection.innerHTML = `
        <div class="bg-white rounded-2xl shadow-lg p-8">
            <div class="text-center mb-8">
                <div class="w-20 h-20 bg-gradient-to-r from-green-400 to-blue-500 rounded-full flex items-center justify-center mx-auto mb-4">
                    <i class="fas fa-trophy text-white text-2xl"></i>
                </div>
                <h2 class="text-3xl font-bold text-gray-900">Analysis Complete!</h2>
                <p class="text-gray-600">Your speech has been analyzed successfully</p>
            </div>

            <!-- Overall Score -->
            <div class="text-center mb-8">
                <div class="inline-block">
                    <div class="score-circle w-32 h-32 bg-gradient-to-r from-blue-500 to-purple-600 rounded-full flex flex-col items-center justify-center text-white mx-auto mb-4">
                        <span class="text-3xl font-bold">${results.overall_score}</span>
                        <span class="text-sm">Overall</span>
                    </div>
                </div>
            </div>

            <!-- Category Scores -->
            <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                <div class="bg-green-50 rounded-xl p-6 text-center">
                    <i class="fas fa-eye text-green-500 text-2xl mb-3"></i>
                    <h3 class="font-semibold text-gray-800 mb-2">Visual Analysis</h3>
                    <div class="text-2xl font-bold text-green-600 mb-2">${results.visual_analysis.score}/10</div>
                    <p class="text-sm text-gray-600">${results.visual_analysis.feedback}</p>
                </div>
                
                <div class="bg-blue-50 rounded-xl p-6 text-center">
                    <i class="fas fa-volume-up text-blue-500 text-2xl mb-3"></i>
                    <h3 class="font-semibold text-gray-800 mb-2">Audio Analysis</h3>
                    <div class="text-2xl font-bold text-blue-600 mb-2">${results.audio_analysis.score}/10</div>
                    <p class="text-sm text-gray-600">${results.audio_analysis.feedback}</p>
                </div>
                
                <div class="bg-purple-50 rounded-xl p-6 text-center">
                    <i class="fas fa-file-alt text-purple-500 text-2xl mb-3"></i>
                    <h3 class="font-semibold text-gray-800 mb-2">Content Analysis</h3>
                    <div class="text-2xl font-bold text-purple-600 mb-2">${results.content_analysis.score}/10</div>
                    <p class="text-sm text-gray-600">${results.content_analysis.feedback}</p>
                </div>
            </div>

            <!-- Recommendations -->
            <div class="bg-yellow-50 rounded-xl p-6 mb-6">
                <h3 class="text-xl font-semibold text-gray-800 mb-4 flex items-center">
                    <i class="fas fa-lightbulb text-yellow-500 mr-2"></i>
                    Recommendations
                </h3>
                <ul class="space-y-2">
                    ${results.recommendations.map(rec => `
                        <li class="flex items-start">
                            <i class="fas fa-check text-green-500 mt-1 mr-3 flex-shrink-0"></i>
                            <span class="text-gray-700">${rec}</span>
                        </li>
                    `).join('')}
                </ul>
            </div>

            <!-- Summary -->
            <div class="bg-gray-50 rounded-xl p-6">
                <h3 class="text-xl font-semibold text-gray-800 mb-3">Summary</h3>
                <p class="text-gray-700 leading-relaxed">${results.summary}</p>
            </div>

            <!-- Action Buttons -->
            <div class="flex justify-center space-x-4 mt-8">
                <button onclick="showNewAnalysis()" class="bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-lg font-medium transition duration-200 flex items-center">
                    <i class="fas fa-plus mr-2"></i>New Analysis
                </button>
                <button onclick="showHistory()" class="bg-gray-600 hover:bg-gray-700 text-white px-6 py-3 rounded-lg font-medium transition duration-200 flex items-center">
                    <i class="fas fa-history mr-2"></i>View History
                </button>
            </div>
        </div>
    `;
}

function showLoading() {
    hideAppSections();
    loadingSection.style.display = 'block';
}

function showError(message) {
    hideAppSections();
    errorSection.style.display = 'block';
    document.getElementById('errorMessage').textContent = message;
}

// Session History functions
async function loadSessionHistory() {
    try {
        const response = await fetch(`${BACKEND_URL}/sessions/history`, {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });
        
        if (!response.ok) throw new Error('Failed to load history');
        
        const sessions = await response.json();
        displaySessionHistory(sessions);
        
    } catch (error) {
        console.error('Error loading history:', error);
        document.getElementById('sessionsList').innerHTML = `
            <div class="text-center py-8">
                <i class="fas fa-exclamation-triangle text-4xl text-gray-400 mb-4"></i>
                <p class="text-gray-600">Failed to load session history</p>
            </div>
        `;
    }
}

function displaySessionHistory(sessions) {
    const sessionsList = document.getElementById('sessionsList');
    const sessionCount = document.getElementById('sessionCount');
    
    sessionCount.textContent = `${sessions.length} session${sessions.length !== 1 ? 's' : ''}`;
    
    if (sessions.length === 0) {
        sessionsList.innerHTML = `
            <div class="text-center py-12">
                <i class="fas fa-video-slash text-6xl text-gray-300 mb-4"></i>
                <h3 class="text-xl font-semibold text-gray-600 mb-2">No analysis sessions yet</h3>
                <p class="text-gray-500 mb-6">Upload your first speech video to get started!</p>
                <button onclick="showNewAnalysis()" class="bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-lg font-medium transition duration-200">
                    Start Your First Analysis
                </button>
            </div>
        `;
        return;
    }
    
    sessionsList.innerHTML = sessions.map(session => `
        <div class="bg-white border border-gray-200 rounded-xl p-6 hover:shadow-md transition duration-200 cursor-pointer" onclick="showSessionDetail('${session.session_id}')">
            <div class="flex items-center justify-between mb-3">
                <h4 class="font-semibold text-gray-800 truncate">${session.filename}</h4>
                <span class="bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm font-medium">
                    ${session.overall_score}/10
                </span>
            </div>
            <div class="flex items-center justify-between text-sm text-gray-600">
                <span>${new Date(session.created_at).toLocaleDateString()}</span>
                ${session.duration_seconds ? `<span>${Math.round(session.duration_seconds)} seconds</span>` : ''}
            </div>
        </div>
    `).join('');
}

async function loadSessionDetail(sessionId) {
    try {
        const response = await fetch(`${BACKEND_URL}/sessions/${sessionId}`, {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });
        
        if (!response.ok) throw new Error('Failed to load session details');
        
        const session = await response.json();
        displaySessionDetail(session);
        
    } catch (error) {
        console.error('Error loading session details:', error);
        document.getElementById('sessionDetailContent').innerHTML = `
            <div class="text-center py-8">
                <i class="fas fa-exclamation-triangle text-4xl text-gray-400 mb-4"></i>
                <p class="text-gray-600">Failed to load session details</p>
            </div>
        `;
    }
}

function displaySessionDetail(session) {
    const content = document.getElementById('sessionDetailContent');
    
    content.innerHTML = `
        <div class="session-detail-header text-center mb-8">
            <h2 class="text-2xl font-bold text-gray-900 mb-2">${session.filename}</h2>
            <p class="text-gray-600">Analyzed on ${new Date(session.created_at).toLocaleString()}</p>
        </div>
        
        <div class="text-center mb-8">
            <div class="inline-block">
                <div class="score-circle w-24 h-24 bg-gradient-to-r from-blue-500 to-purple-600 rounded-full flex flex-col items-center justify-center text-white mx-auto mb-2">
                    <span class="text-2xl font-bold">${session.overall_score}</span>
                    <span class="text-xs">Overall</span>
                </div>
            </div>
        </div>
        
        <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            <div class="text-center p-4">
                <div class="text-2xl font-bold text-green-600 mb-1">${session.visual_score}</div>
                <div class="text-sm text-gray-600">Visual Score</div>
            </div>
            <div class="text-center p-4">
                <div class="text-2xl font-bold text-blue-600 mb-1">${session.audio_score}</div>
                <div class="text-sm text-gray-600">Audio Score</div>
            </div>
            <div class="text-center p-4">
                <div class="text-2xl font-bold text-purple-600 mb-1">${session.content_score}</div>
                <div class="text-sm text-gray-600">Content Score</div>
            </div>
        </div>
        
        <div class="space-y-6">
            <div class="bg-white border border-gray-200 rounded-xl p-6">
                <h4 class="text-lg font-semibold text-gray-800 mb-3">Summary</h4>
                <p class="text-gray-700 leading-relaxed">${session.summary}</p>
            </div>
            
            <div class="bg-white border border-gray-200 rounded-xl p-6">
                <h4 class="text-lg font-semibold text-gray-800 mb-3">Recommendations</h4>
                <ul class="space-y-2">
                    ${session.recommendations.map(rec => `
                        <li class="flex items-start">
                            <i class="fas fa-check text-green-500 mt-1 mr-3 flex-shrink-0"></i>
                            <span class="text-gray-700">${rec}</span>
                        </li>
                    `).join('')}
                </ul>
            </div>
        </div>
    `;
}

// Utility functions
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification bg-${type === 'error' ? 'red' : type === 'success' ? 'green' : 'blue'}-500 text-white px-6 py-3 rounded-lg shadow-lg fade-in`;
    notification.textContent = message;
    
    const container = document.getElementById('notificationContainer');
    container.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 3000);
}

function showLoadingState(message) {
    // You can implement a loading state for auth forms if needed
}

function clearAuthForms() {
    document.getElementById('loginForm').reset();
    document.getElementById('registerForm').reset();
}

// Export functions for HTML onclick
window.showSessionDetail = showSessionDetail;
window.showHistory = showHistory;
window.showNewAnalysis = showNewAnalysis;