import React, { useState } from "react";
import {
  Box, Button, TextField, Typography, CircularProgress, Alert,
  Table, TableBody, TableCell, TableHead, TableRow, Paper, Chip,
} from "@mui/material";
import {
  PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer,
} from "recharts";
import { classifyBatch } from "../services/classifyApi";

const CATEGORY_COLORS = {
  World: "#1976d2",
  Sports: "#4caf50",
  Business: "#ff9800",
  Technology: "#9c27b0",
};

export default function BatchClassifyPage() {
  const [input, setInput] = useState("");
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleBatch = async () => {
    const texts = input.split("\n").map((l) => l.trim()).filter(Boolean);
    if (!texts.length) return;
    setLoading(true);
    setError("");
    try {
      const res = await classifyBatch(texts);
      setResults(res.data.map((r, i) => ({
        text: texts[i].length > 60 ? texts[i].slice(0, 60) + "..." : texts[i],
        category: r.category,
        confidence: r.confidence,
      })));
    } catch {
      setError("Cannot connect to API. Make sure backend is running on port 8000.");
    } finally {
      setLoading(false);
    }
  };

  // pie chart data
  const counts = results.reduce((acc, r) => {
    acc[r.category] = (acc[r.category] || 0) + 1;
    return acc;
  }, {});
  const pieData = Object.entries(counts).map(([name, value]) => ({ name, value }));

  return (
    <Box>
      <TextField
        fullWidth multiline rows={5}
        label="Enter multiple news texts (one per line)"
        value={input}
        onChange={(e) => setInput(e.target.value)}
        variant="outlined"
      />
      <Button
        variant="contained" size="large"
        onClick={handleBatch}
        disabled={loading || !input.trim()}
        sx={{ mt: 2 }}
      >
        {loading ? <CircularProgress size={22} color="inherit" /> : "Classify Batch"}
      </Button>

      {error && <Alert severity="error" sx={{ mt: 2 }}>{error}</Alert>}

      {results.length > 0 && (
        <Box sx={{ mt: 3 }}>
          <Typography variant="h6" gutterBottom>Category Distribution</Typography>
          <ResponsiveContainer width="100%" height={250}>
            <PieChart>
              <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
                {pieData.map((entry, i) => (
                  <Cell key={i} fill={CATEGORY_COLORS[entry.name] || "#666"} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>

          <Typography variant="h6" sx={{ mt: 3 }} gutterBottom>Results</Typography>
          <Paper>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>#</TableCell>
                  <TableCell>Text</TableCell>
                  <TableCell>Category</TableCell>
                  <TableCell>Confidence (%)</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {results.map((r, i) => (
                  <TableRow key={i}>
                    <TableCell>{i + 1}</TableCell>
                    <TableCell>{r.text}</TableCell>
                    <TableCell>
                      <Chip
                        label={r.category}
                        size="small"
                        sx={{ bgcolor: CATEGORY_COLORS[r.category] || "#666", color: "white" }}
                      />
                    </TableCell>
                    <TableCell>{r.confidence}%</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Paper>
        </Box>
      )}
    </Box>
  );
}
