const express = require('express');
const bcrypt = require('bcryptjs');
const jwt = require('jsonwebtoken');
const { PrismaClient } = require('@prisma/client');
const { authenticateToken } = require('../middlewares/auth');

const router = express.Router();
const prisma = new PrismaClient();

// ==========================================
// 1. АВТЕНТИФІКАЦІЯ (PUBLIC ENDPOINT)
// ==========================================

// POST /api/auth/login -> отримання JWT токена
router.post('/auth/login', async (req, res) => {
  try {
    const { email, password } = req.body;

    // Проста валідація вхідних даних
    if (!email || !password) {
      return res.status(400).json({
        error: 'Bad Request',
        message: 'Email and password are required',
      });
    }

    // Шукаємо користувача в БД
    const user = await prisma.user.findUnique({ where: { email } });
    if (!user) {
      return res.status(401).json({
        error: 'Unauthorized',
        message: 'Invalid email or password',
      });
    }

    // Перевіряємо хеш пароля
    const isPasswordValid = await bcrypt.compare(password, user.password);
    if (!isPasswordValid) {
      return res.status(401).json({
        error: 'Unauthorized',
        message: 'Invalid email or password',
      });
    }

    // Генеруємо JWT токен
    const secretKey = process.env.JWT_SECRET || 'super-secret-key-for-mentors-2026';
    const token = jwt.sign(
      { userId: user.id, email: user.email, role: user.role },
      secretKey,
      { expiresIn: '24h' }
    );

    return res.json({ token, role: user.role });
  } catch (err) {
    return res.status(500).json({ error: 'Internal Error', detail: err.message });
  }
});

// ==========================================
// 2. ДОКТОРУ (PROTECTED ENDPOINTS)
// ==========================================

// POST /api/doctors -> створити лікаря
router.post('/doctors', authenticateToken, async (req, res) => {
  try {
    const { fullName, specialty, licenseNumber } = req.body;

    if (!fullName || !specialty || !licenseNumber) {
      return res.status(400).json({
        error: 'Bad Request',
        message: 'fullName, specialty, and licenseNumber are required',
      });
    }

    const doctor = await prisma.doctor.create({
      data: { fullName, specialty, licenseNumber },
    });

    return res.status(201).json(doctor);
  } catch (err) {
    return res.status(500).json({ error: 'Internal Error', detail: err.message });
  }
});

// GET /api/doctors -> отримати список лікарів
router.get('/doctors', authenticateToken, async (req, res) => {
  try {
    const doctors = await prisma.doctor.findMany({
      include: { patients: true },
    });
    return res.json(doctors);
  } catch (err) {
    return res.status(500).json({ error: 'Internal Error', detail: err.message });
  }
});

// ==========================================
// 3. ПАЦІЄНТИ (PROTECTED ENDPOINTS)
// ==========================================

// POST /api/patients -> додати пацієнта
router.post('/patients', authenticateToken, async (req, res) => {
  try {
    const { doctorId, fullName, dob, phone } = req.body;

    if (!doctorId || !fullName || !dob || !phone) {
      return res.status(400).json({
        error: 'Bad Request',
        message: 'doctorId, fullName, dob, and phone are required',
      });
    }

    const patient = await prisma.patient.create({
      data: { doctorId, fullName, dob, phone },
    });

    return res.status(201).json(patient);
  } catch (err) {
    return res.status(500).json({ error: 'Internal Error', detail: err.message });
  }
});


// GET /api/patients -> отримати список пацієнтів
router.get('/patients', authenticateToken, async (req, res) => {
  try {
    const patients = await prisma.patient.findMany({
      include: { doctor: true, appointments: true },
    });
    return res.json(patients);
  } catch (err) {
    return res.status(500).json({ error: 'Internal Error', detail: err.message });
  }
});

// GET /api/patients/:id -> отримати конкретного пацієнта
router.get('/patients/:id', authenticateToken, async (req, res) => {
  try {
    const patient = await prisma.patient.findUnique({
      where: { id: req.params.id },
      include: {
        doctor: true,
        appointments: true,
      },
    });

    if (!patient) {
      return res.status(404).json({
        error: 'Not Found',
        message: 'Patient not found',
      });
    }

    return res.json(patient);
  } catch (err) {
    return res.status(500).json({
      error: 'Internal Error',
      detail: err.message,
    });
  }
});

// ==========================================
// 4. ПРИЙОМИ / ВІЗИТИ (PROTECTED ENDPOINTS)
// ==========================================

// POST /api/appointments -> записати на прийом
router.post('/appointments', authenticateToken, async (req, res) => {
  try {
    const { patientId, scheduledAt, reason } = req.body;

    if (!patientId || !scheduledAt || !reason) {
      return res.status(400).json({
        error: 'Bad Request',
        message: 'patientId, scheduledAt, and reason are required',
      });
    }

    const appointment = await prisma.appointment.create({
      data: {
        patientId,
        scheduledAt: new Date(scheduledAt),
        reason,
      },
    });

    return res.status(201).json(appointment);
  } catch (err) {
    return res.status(500).json({ error: 'Internal Error', detail: err.message });
  }
});
// GET /api/appointments/:id -> отримати конкретний прийом
router.get('/appointments/:id', authenticateToken, async (req, res) => {
  try {
    const appointment = await prisma.appointment.findUnique({
      where: { id: req.params.id },
      include: {
        patient: true,
        prescriptions: true,
      },
    });

    if (!appointment) {
      return res.status(404).json({
        error: 'Not Found',
        message: 'Appointment not found',
      });
    }

    return res.json(appointment);
  } catch (err) {
    return res.status(500).json({
      error: 'Internal Error',
      detail: err.message,
    });
  }
});
// GET /api/appointments -> список прийомів
router.get('/appointments', authenticateToken, async (req, res) => {
  try {
    const appointments = await prisma.appointment.findMany({
      include: { patient: true, prescriptions: true },
    });
    return res.json(appointments);
  } catch (err) {
    return res.status(500).json({ error: 'Internal Error', detail: err.message });
  }
});

// ==========================================
// 5. РЕЦЕПТИ (PROTECTED ENDPOINTS)
// ==========================================

// POST /api/prescriptions -> виписати рецепт
router.post('/prescriptions', authenticateToken, async (req, res) => {
  try {
    const { appointmentId, medication, dosage, notes } = req.body;

    if (!appointmentId || !medication || !dosage) {
      return res.status(400).json({
        error: 'Bad Request',
        message: 'appointmentId, medication, and dosage are required',
      });
    }

    const prescription = await prisma.prescription.create({
      data: { appointmentId, medication, dosage, notes },
    });

    return res.status(201).json(prescription);
  } catch (err) {
    return res.status(500).json({ error: 'Internal Error', detail: err.message });
  }
});

// GET /api/prescriptions -> список рецептів
router.get('/prescriptions', authenticateToken, async (req, res) => {
  try {
    const prescriptions = await prisma.prescription.findMany({
      include: { appointment: true },
    });
    return res.json(prescriptions);
  } catch (err) {
    return res.status(500).json({ error: 'Internal Error', detail: err.message });
  }
});

module.exports = router;