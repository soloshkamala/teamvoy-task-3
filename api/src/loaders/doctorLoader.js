const DataLoader = require("dataloader");
const { PrismaClient } = require("@prisma/client");

const prisma = new PrismaClient();

const doctorLoader = new DataLoader(async (ids) => {
  const doctors = await prisma.doctor.findMany({
    where: {
      id: {
        in: [...ids],
      },
    },
  });

  const doctorMap = {};

  doctors.forEach((doctor) => {
    doctorMap[doctor.id] = doctor;
  });

  return ids.map((id) => doctorMap[id]);
});

module.exports = doctorLoader;