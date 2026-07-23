const { gql } = require('graphql-tag');

const typeDefs = gql`
  type Doctor {
    id: ID!
    fullName: String!
    specialty: String!
    licenseNumber: String!
    patients: [Patient!]!
    createdAt: String!
  }

  type Patient {
    id: ID!
    doctorId: ID!
    doctor: Doctor!
    fullName: String!
    dob: String!
    phone: String!
    appointments: [Appointment!]!
    createdAt: String!
  }

  type Appointment {
    id: ID!
    patientId: ID!
    patient: Patient!
    scheduledAt: String!
    reason: String!
    status: String!
    prescriptions: [Prescription!]!
    createdAt: String!
  }

  type Prescription {
    id: ID!
    appointmentId: ID!
    appointment: Appointment!
    medication: String!
    dosage: String!
    notes: String
    createdAt: String!
  }

  type Query {
    doctor(id: ID!): Doctor
    doctors: [Doctor!]!

    patient(id: ID!): Patient
    patients: [Patient!]!

    appointment(id: ID!): Appointment
    appointments: [Appointment!]!
  }

  type Mutation {
    createDoctor(
      fullName: String!
      specialty: String!
      licenseNumber: String!
    ): Doctor!

    createPatient(
      doctorId: ID!
      fullName: String!
      dob: String!
      phone: String!
    ): Patient!

    createAppointment(
      patientId: ID!
      scheduledAt: String!
      reason: String!
    ): Appointment!

    createPrescription(
      appointmentId: ID!
      medication: String!
      dosage: String!
      notes: String
    ): Prescription!
  }
`;

module.exports = typeDefs;