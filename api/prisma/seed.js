const { PrismaClient } = require('@prisma/client');
const bcrypt = require('bcryptjs');

const prisma = new PrismaClient();

async function main() {
  console.log('Starting database seeding...');

  await prisma.prescription.deleteMany();
  await prisma.appointment.deleteMany();
  await prisma.patient.deleteMany();
  await prisma.doctor.deleteMany();
  await prisma.user.deleteMany();

  const hashedPassword = await bcrypt.hash('admin123', 10);
  const user = await prisma.user.create({
    data: {
      email: 'admin@healthflow.com',
      password: hashedPassword,
      role: 'ADMIN',
    },
  });

  console.log(`Created admin user: ${user.email}`);

  const doctor = await prisma.doctor.create({
    data: {
      fullName: 'Д-р Олена Ковальчук',
      specialty: 'Кардіологія',
      licenseNumber: 'MD-99823',
    },
  });

  console.log(` Created initial doctor: ${doctor.fullName} (ID: ${doctor.id})`);
  console.log('Seeding finished successfully!');
}

main()
  .catch((e) => {
    console.error(' Error during seeding:', e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });