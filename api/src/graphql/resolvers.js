const { PrismaClient } = require('@prisma/client');
const prisma = new PrismaClient();

const resolvers = {
  Query: {
  doctor: async (_, { id }) => {
    return await prisma.doctor.findUnique({
      where: { id },
    });
  },

  doctors: async () => {
    return await prisma.doctor.findMany();
  },

  patients: async () => {
    return await prisma.patient.findMany();
  },

  patient: async (_, { id }) => {
    return await prisma.patient.findUnique({
      where: { id },
    });
  },

  appointments: async () => {
    return await prisma.appointment.findMany();
  },

  appointment: async (_, { id }) => {
    return await prisma.appointment.findUnique({
      where: { id },
    });
  },
},

  Doctor: {
    patients: async (parent) => {
      return await prisma.patient.findMany({ where: { doctorId: parent.id } });
    },
  },

  Patient: {
    doctor: async (parent, args, context) => {
        return context.loaders.doctorLoader.load(parent.doctorId);
    },
    appointments: async (parent) => {
      return await prisma.appointment.findMany({ where: { patientId: parent.id } });
    },
  },

  Appointment: {
    patient: async (parent) => {
      return await prisma.patient.findUnique({ where: { id: parent.patientId } });
    },
    prescriptions: async (parent) => {
      return await prisma.prescription.findMany({ where: { appointmentId: parent.id } });
    },
  },

  Prescription: {
    appointment: async (parent) => {
      return await prisma.appointment.findUnique({ where: { id: parent.appointmentId } });
    },
  },

  Mutation: {
    createDoctor: async (_, { fullName, specialty, licenseNumber }, context) => {
      if (!context.user) {
        throw new Error('Not authenticated! Please provide a valid Bearer token.');
      }
      return await prisma.doctor.create({
        data: { fullName, specialty, licenseNumber },
      });
    },

    createPatient: async (_, { doctorId, fullName, dob, phone }, context) => {
      if (!context.user) {
        throw new Error('Not authenticated! Please provide a valid Bearer token.');
      }
      return await prisma.patient.create({
        data: {
          doctorId,
          fullName,
          dob,
          phone,
        },
      });
    },

    createAppointment: async (_, { patientId, scheduledAt, reason }, context) => {
      if (!context.user) {
        throw new Error('Not authenticated! Please provide a valid Bearer token.');
      }
      return await prisma.appointment.create({
        data: {
          patientId,
          scheduledAt,
          reason,
          status: 'PENDING',
        },
      });
    },

    createPrescription: async (_, { appointmentId, medication, dosage, notes }, context) => {
      if (!context.user) {
        throw new Error('Not authenticated! Please provide a valid Bearer token.');
      }
      return await prisma.prescription.create({
        data: {
          appointmentId,
          medication,
          dosage,
          notes,
        },
      });
    },
  },
};

module.exports = resolvers;