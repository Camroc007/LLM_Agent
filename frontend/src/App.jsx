import React, { useState } from 'react';
import axios from 'axios';
import './App.css'; // Ensure you have basic CSS

function App() {
  const [message, setMessage] = useState('');
  const [chatHistory, setChatHistory] = useState([]);
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {
    if (!message.trim()) return;

    // Add user message to history
    const userMsg = { sender: 'user', text: message };
    setChatHistory(prev => [...prev, userMsg]);
    setLoading(true);

    try {
      // Prepare context (simple history string)
      const context = chatHistory.map(c => `${c.sender}: ${c.text}`).join('\n');

      const res = await axios.post('http://localhost:8000/chat/', {
        message: message,
        context: context
      });

      const botMsg = { sender: 'bot', text: res.data.response };
      setChatHistory(prev => [...prev, botMsg]);
    } catch (error) {
      console.error(error);
      const errMsg = { sender: 'bot', text: 'Error connecting to agent.' };
      setChatHistory(prev => [...prev, errMsg]);
    } finally {
      setMessage('');
      setLoading(false);
    }
  };

  const handleUpload = async () => {
    if (!file) return;
    const formData = new FormData();
    formData.append('file', file);

    try {
      await axios.post('http://localhost:8000/upload/', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      alert(`File ${file.name} uploaded successfully!`);
    } catch (error) {
      console.error(error);
      alert('Upload failed');
    }
  };

  return (
    <div className="app-container">
      <h1>Coding Agent Dashboard</h1>
      
      {/* File Upload Section */}
      <div className="upload-section">
        <input type="file" onChange={(e) => setFile(e.target.files[0])} />
        <button onClick={handleUpload}>Upload File (Docx/Excel)</button>
      </div>

      {/* Chat Window */}
      <div className="chat-window">
        {chatHistory.map((msg, idx) => (
          <div key={idx} className={msg.sender === 'user' ? 'user-msg' : 'bot-msg'}>
            <strong>{msg.sender === 'user' ? 'You' : 'Agent'}:</strong>
            <pre>{msg.text}</pre>
          </div>
        ))}
        {loading && <div className="bot-msg"><em>Agent is thinking...</em></div>}
      </div>

      {/* Input Area */}
      <div className="input-area">
        <input 
          type="text" 
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Ask me to generate code or analyze files..."
        />
        <button onClick={handleSend} disabled={loading}>Send</button>
      </div>
    </div>
  );
}

export default App;
