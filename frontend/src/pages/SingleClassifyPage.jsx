import React, { useState } from "react";
import {
  Box, Button, TextField, Typography, CircularProgress, Chip, Alert,
} from "@mui/material";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell,
} from "recharts";
import { classifySingle } from "../services/classifyApi";

const CATEGORY_COLORS = {
  World: "#1976d2",
  Sports: "#4caf50",
  Business: "#ff9800",
  Technology: "#9c27b0",
};

export default function SingleClassifyPage() {
  const [text, setText] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleClassify = async () => {
    if (!text.trim()) return;
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const res = await classifySingle(text);
      setResult(res.data);
    } catch {
      setError("Cannot connect to API. Make sure backend is running on port 8000.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box>
      <TextField
        fullWidth multiline rows={4}
        label="Enter news text to classify"
        value={text}
        onChange={(e) => setText(e.target.value)}
        variant="outlined"
      />
      <Button
        variant="contained" size="large"
        onClick={handleClassify}
        disabled={loading || !text.trim()}
        sx={{ mt: 2 }}
      >
        {loading ? <CircularProgress size={22} color="inherit" /> : "Classify"}
      </Button>

      {error && <Alert severity="error" sx={{ mt: 2 }}>{error}</Alert>}

      {result && (
        <Box sx={{ mt: 3, p: 2, border: "1px solid #e0e0e0", borderRadius: 2 }}>
          <Chip
            label={result.category}
            sx={{
              fontSize: 15, p: 2, mb: 2,
              bgcolor: CATEGORY_COLORS[result.category] || "#666",
              color: "white",
            }}
          />
          <Typography variant="body2" color="text.secondary" gutterBottom>
            Confidence: {result.confidence}%
          </Typography>

          <Typography variant="subtitle2" sx={{ mt: 2 }} gutterBottom>
            Top 3 Categories
          </Typography>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={result.top3} layout="vertical">
              <XAxis type="number" domain={[0, 100]} unit="%" />
              <YAxis type="category" dataKey="category" width={90} />
              <Tooltip formatter={(v) => `${v}%`} />
              <Bar dataKey="score">
                {result.top3.map((entry, i) => (
                  <Cell key={i} fill={CATEGORY_COLORS[entry.category] || "#666"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </Box>
      )}
    </Box>
  );
}
