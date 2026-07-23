const jwt = require('jsonwebtoken');

const authenticateToken = (req, res, next) => {

  const authHeader = req.headers['authorization'];

  const token = authHeader && authHeader.split(' ')[1];

  if (!token) {
    return res.status(401).json({
      error: 'Unauthorized',
      message: 'Access denied. JWT token is required.',
    });
  }
  const secretKey = process.env.JWT_SECRET || 'super-secret-key-for-mentors-2026';

  jwt.verify(token, secretKey, (err, user) => {
    if (err) {
      return res.status(403).json({
        error: 'Forbidden',
        message: 'Invalid or expired JWT token.',
      });
    }

    req.user = user;
    next();
  });
};

module.exports = { authenticateToken };