import React, { useState, useEffect, useRef } from 'react';
import './App.css';
import { conversationApi } from './api';
import { Conversation, Message, Artifact } from './types';

function App() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConversation, setCurrentConversation] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [currentArtifact, setCurrentArtifact] = useState<Artifact | null>(null);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [compactionOccurred, setCompactionOccurred] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Load conversations on mount
  useEffect(() => {
    loadConversations();
  }, []);

  // Scroll to bottom when messages change
  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadConversations = async () => {
    try {
      const convs = await conversationApi.list();
      setConversations(convs);
    } catch (err) {
      console.error('Error loading conversations:', err);
      setError('Failed to load conversations');
    }
  };

  const createNewConversation = async () => {
    try {
      const newConv = await conversationApi.create();
      setConversations([newConv, ...conversations]);
      setCurrentConversation(newConv);
      setMessages([]);
      setCurrentArtifact(null);
      setError(null);
      setCompactionOccurred(false);
    } catch (err) {
      console.error('Error creating conversation:', err);
      setError('Failed to create conversation');
    }
  };

  const selectConversation = async (conversation: Conversation) => {
    try {
      const fullConv = await conversationApi.get(conversation.id);
      setCurrentConversation(fullConv);
      setMessages(fullConv.messages || []);

      // Get the current artifact
      const currentArt = fullConv.artifacts?.find(a => a.is_current);
      setCurrentArtifact(currentArt || null);

      setError(null);
      setCompactionOccurred(!!fullConv.compacted_at);
    } catch (err) {
      console.error('Error loading conversation:', err);
      setError('Failed to load conversation');
    }
  };

  const sendMessage = async () => {
    if (!inputMessage.trim() || !currentConversation || isLoading) {
      return;
    }

    const messageContent = inputMessage.trim();
    setInputMessage('');
    setIsLoading(true);
    setError(null);

    try {
      const response = await conversationApi.chat(currentConversation.id, messageContent);

      // Add both user and assistant messages
      setMessages(prev => [
        ...prev,
        response.message
      ]);

      // Update artifact if present
      if (response.artifact) {
        setCurrentArtifact(response.artifact);
      }

      // Show compaction notice if it occurred
      if (response.compaction_occurred) {
        setCompactionOccurred(true);
        setTimeout(() => setCompactionOccurred(false), 5000);
      }

      // Reload conversation to get the user message as well
      const fullConv = await conversationApi.get(currentConversation.id);
      setMessages(fullConv.messages || []);

    } catch (err: any) {
      console.error('Error sending message:', err);
      setError(err.response?.data?.detail || 'Failed to send message');
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  return (
    <div className="app">
      {/* Sidebar */}
      <div className="sidebar">
        <div className="sidebar-header">
          <h1>Chat History</h1>
          <button className="new-chat-button" onClick={createNewConversation}>
            + New Conversation
          </button>
        </div>
        <div className="conversations-list">
          {conversations.map(conv => (
            <div
              key={conv.id}
              className={`conversation-item ${currentConversation?.id === conv.id ? 'active' : ''}`}
              onClick={() => selectConversation(conv)}
            >
              <div className="conversation-title">{conv.title}</div>
              <div className="conversation-date">{formatDate(conv.updated_at)}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="chat-container">
        {currentConversation ? (
          <>
            <div className="chat-header">
              <h2>{currentConversation.title}</h2>
              {compactionOccurred && (
                <div className="compaction-notice">
                  History compaction occurred - older messages have been summarized to save space
                </div>
              )}
            </div>

            {error && <div className="error-message">{error}</div>}

            <div className="messages-container">
              {messages.map(msg => (
                <div key={msg.id} className={`message ${msg.role}`}>
                  <div className="message-content">{msg.content}</div>
                </div>
              ))}
              {isLoading && (
                <div className="message loading-message">
                  Thinking...
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            <div className="input-container">
              <div className="input-wrapper">
                <textarea
                  className="message-input"
                  value={inputMessage}
                  onChange={(e) => setInputMessage(e.target.value)}
                  onKeyPress={handleKeyPress}
                  placeholder="Type your message... (Shift+Enter for new line)"
                  disabled={isLoading}
                />
                <button
                  className="send-button"
                  onClick={sendMessage}
                  disabled={isLoading || !inputMessage.trim()}
                >
                  Send
                </button>
              </div>
            </div>
          </>
        ) : (
          <div className="empty-state">
            Select a conversation or create a new one to start chatting
          </div>
        )}
      </div>

      {/* Artifact Panel */}
      {currentConversation && (
        <div className="artifact-panel">
          {currentArtifact ? (
            <>
              <div className="artifact-header">
                <h3>{currentArtifact.title}</h3>
                <div className="artifact-meta">
                  {currentArtifact.artifact_type}
                  {currentArtifact.language && ` (${currentArtifact.language})`}
                </div>
              </div>
              <div className="artifact-content">
                <pre className="artifact-code">
                  <code>{currentArtifact.content}</code>
                </pre>
              </div>
            </>
          ) : (
            <div className="no-artifact">
              No artifacts yet. Code and documents generated by the AI will appear here.
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default App;
