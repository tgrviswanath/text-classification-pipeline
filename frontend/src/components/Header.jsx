import React from "react";
import { AppBar, Toolbar, Typography } from "@mui/material";
import CategoryIcon from "@mui/icons-material/Category";

export default function Header() {
  return (
    <AppBar position="static">
      <Toolbar>
        <CategoryIcon sx={{ mr: 1 }} />
        <Typography variant="h6" fontWeight="bold">
          Text Classification Pipeline
        </Typography>
      </Toolbar>
    </AppBar>
  );
}
