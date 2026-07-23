const express = require('express');
const cors = require('cors');
const jwt = require('jsonwebtoken');
const { ApolloServer } = require('@apollo/server');
const { expressMiddleware } = require('@apollo/server/express4');
const { ApolloServerPluginLandingPageLocalDefault } = require('@apollo/server/plugin/landingPage/default');
const doctorLoader = require("./loaders/doctorLoader");

const typeDefs = require('./graphql/schema');
const resolvers = require('./graphql/resolvers');
const apiRoutes = require('./routes/api');

const app = express();
const PORT = process.env.PORT || 4000;

async function startServer() {
  const server = new ApolloServer({
    typeDefs,
    resolvers,
    plugins: [
      ApolloServerPluginLandingPageLocalDefault({ embed: true }),
    ],
  });

  await server.start();


  app.use(cors());
  app.use(express.json());

  app.get('/', (req, res) => {
    res.json({
      message: 'HealthFlow Medical CRM API is running!',
      endpoints: {
        rest: '/api',
        graphql: '/graphql',
      },
    });
  });

  app.use('/api', apiRoutes);

  app.use(
    '/graphql',
    express.json(),
    expressMiddleware(server, {
      context: async ({ req }) => {
        const authHeader = req.headers.authorization || '';
        let user = null;

        console.log("--- ВХІДНИЙ ЗАПИТ ДО GRAPHQL ---");
        console.log("Отриманий заголовок Authorization:", authHeader ? authHeader.substring(0, 20) + "..." : "ВІДСУТНІЙ");

        if (authHeader.startsWith('Bearer ')) {
          const token = authHeader.split(' ')[1];
          try {
            user = jwt.verify(token, process.env.JWT_SECRET || 'your-secret-key');
            console.log("Успішно розшифровано користувача:", user);
          } catch (e) {
            console.log("Помилка верифікації токена:", e.message);
          }
        } else {
          console.log("Заголовок Bearer не знайдено або він має неправильний формат!");
        }

        return {
    req,
    user,
    loaders: {
        doctorLoader,
    },
};
      },
    })
  );

  app.listen(PORT, () => {
    console.log(`Server ready at http://localhost:${PORT}`);
    console.log(`GraphQL endpoint: http://localhost:${PORT}/graphql`);
  });
}

startServer().catch((err) => {
  console.error('Failed to start server:', err);
});