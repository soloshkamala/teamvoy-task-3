const express = require("express");
const { PrismaClient } = require("@prisma/client");
const { authenticateToken } = require("../middlewares/auth");

const prisma = new PrismaClient();
const router = express.Router();

router.post("/", authenticateToken, async (req, res) => {
  try {
    const { appointmentId, medication, dosage, notes } = req.body;

    const prescription = await prisma.prescription.create({
      data: {
        appointmentId,
        medication,
        dosage,
        notes,
      },
    });

    res.status(201).json(prescription);
  } catch (err) {
    console.error(err);
    res.status(500).json({
      error: "Failed to create prescription",
      message: err.message,
    });
  }
});

module.exports = router;