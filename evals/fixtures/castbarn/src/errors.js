'use strict';

// Every error a handler raises on purpose is an AppError; the server turns
// `status` into the HTTP status. Anything else becomes a 500.
class AppError extends Error {
  constructor(status, message) {
    super(message);
    this.name = 'AppError';
    this.status = status;
  }
}

const badRequest = (message) => new AppError(400, message);
const unauthorized = (message = 'sign in first') => new AppError(401, message);
const forbidden = (message = 'not allowed') => new AppError(403, message);
const notFound = (what) => new AppError(404, `${what} not found`);

module.exports = { AppError, badRequest, unauthorized, forbidden, notFound };
