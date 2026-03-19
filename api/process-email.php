<?php
require_once __DIR__ . DIRECTORY_SEPARATOR . '_env.php';

// Upstream FastAPI endpoint (keep it internal).
$upstream = env('BACKEND_UPSTREAM', 'http://127.0.0.1:8000/api/process-email');

// Allow preflight
if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
  header('Access-Control-Allow-Origin: *');
  header('Access-Control-Allow-Methods: POST, OPTIONS');
  header('Access-Control-Allow-Headers: Content-Type');
  http_response_code(204);
  exit;
}

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
  http_response_code(405);
  header('Content-Type: application/json; charset=utf-8');
  echo json_encode(['error' => 'Method not allowed']);
  exit;
}

$ch = curl_init($upstream);

// Forward fields
$postFields = [];

foreach (['source', 'subject', 'from', 'text'] as $k) {
  if (isset($_POST[$k])) {
    $postFields[$k] = $_POST[$k];
  }
}

// Forward file if present
if (!empty($_FILES) && isset($_FILES['file']) && $_FILES['file']['error'] === UPLOAD_ERR_OK) {
  $tmp = $_FILES['file']['tmp_name'];
  $name = $_FILES['file']['name'] ?? 'upload';
  $type = $_FILES['file']['type'] ?? 'application/octet-stream';
  $postFields['file'] = new CURLFile($tmp, $type, $name);
}

curl_setopt_array($ch, [
  CURLOPT_POST => true,
  CURLOPT_POSTFIELDS => $postFields,
  CURLOPT_RETURNTRANSFER => true,
  CURLOPT_HEADER => true,
  CURLOPT_TIMEOUT => 30,
]);

$response = curl_exec($ch);
if ($response === false) {
  $err = curl_error($ch);
  curl_close($ch);
  http_response_code(502);
  header('Content-Type: application/json; charset=utf-8');
  echo json_encode(['error' => 'Upstream request failed', 'detail' => $err]);
  exit;
}

$status = curl_getinfo($ch, CURLINFO_HTTP_CODE);
$headerSize = curl_getinfo($ch, CURLINFO_HEADER_SIZE);
$rawHeaders = substr($response, 0, $headerSize);
$body = substr($response, $headerSize);
curl_close($ch);

http_response_code($status);
header('Content-Type: application/json; charset=utf-8');

// Forward X-Request-Id if present
if (preg_match('/^x-request-id:\s*(.+)$/im', $rawHeaders, $m)) {
  header('X-Request-Id: ' . trim($m[1]));
}

echo $body;
?>
