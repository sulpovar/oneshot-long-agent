import axios from 'axios';
import { Conversation, ChatResponse } from './types';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const conversationApi = {
  // Create a new conversation
  create: async (title?: string): Promise<Conversation> => {
    const response = await api.post('/conversations', { title: title || 'New Conversation' });
    return response.data;
  },

  // List all conversations
  list: async (): Promise<Conversation[]> => {
    const response = await api.get('/conversations');
    return response.data;
  },

  // Get a specific conversation with messages and artifacts
  get: async (conversationId: number): Promise<Conversation> => {
    const response = await api.get(`/conversations/${conversationId}`);
    return response.data;
  },

  // Send a chat message
  chat: async (conversationId: number, message: string, model?: string): Promise<ChatResponse> => {
    const response = await api.post(`/conversations/${conversationId}/chat`, {
      message,
      model,
    });
    return response.data;
  },

  // Delete a conversation
  delete: async (conversationId: number): Promise<void> => {
    await api.delete(`/conversations/${conversationId}`);
  },
};

export default api;
