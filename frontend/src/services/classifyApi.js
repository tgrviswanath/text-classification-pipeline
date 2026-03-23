import axios from "axios";

const API = axios.create({
  baseURL: process.env.REACT_APP_API_URL || "http://localhost:8000",
});

export const classifySingle = (text) =>
  API.post("/api/v1/classify", { text });

export const classifyBatch = (texts) =>
  API.post("/api/v1/classify/batch", { texts });
