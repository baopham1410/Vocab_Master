// Import các thư viện Firebase
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.8.0/firebase-app.js";
import { getAuth } from "https://www.gstatic.com/firebasejs/10.8.0/firebase-auth.js";
import { getFirestore } from "https://www.gstatic.com/firebasejs/10.8.0/firebase-firestore.js";

// Your web app's Firebase configuration
const firebaseConfig = {
  apiKey: "AIzaSyANW3LTfORhUFxnh1LCtRQL06CDJ59s25Q",
  authDomain: "vocabmasterbao.firebaseapp.com",
  projectId: "vocabmasterbao",
  storageBucket: "vocabmasterbao.firebasestorage.app",
  messagingSenderId: "597771197796",
  appId: "1:597771197796:web:522cd366b9f8d5df202e71"
};

// Khởi tạo và xuất ra để dùng ở các file khác
const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const db = getFirestore(app);