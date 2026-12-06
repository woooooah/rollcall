import { useEffect, useState } from "react";
import { api, errorMessage } from "../api/client.js";
import { useAuth } from "../auth/auth.js";

const ROLE_LABELS = { ADMIN: "Administrator", COORDINATOR: "Coordinator", LECTURER: "Lecturer" };

const STAT_ITEMS = [
  ["assigned", "Assigned lessons"],
  ["confirmed", "Confirmed (present)"],
  ["absent", "Absent"],
  ["pending", "Pending review"],
];

export default function ProfilePage() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/assignments/stats/")
      .then(setStats)
      .catch((err) => setError(errorMessage(err)));
  }, []);

  return (
    <div>
      <h1 className="mb-3 text-xl font-semibold">Profile</h1>
      <dl className="card mb-6 grid grid-cols-[8rem_1fr] gap-y-2 text-sm">
        <dt className="font-medium text-gray-600">Name</dt>
        <dd>{user.full_name}</dd>
        <dt className="font-medium text-gray-600">Email</dt>
        <dd>{user.email}</dd>
        <dt className="font-medium text-gray-600">Role</dt>
        <dd>{ROLE_LABELS[user.role] ?? user.role}</dd>
      </dl>

      <h2 className="mb-3 text-lg font-semibold">My statistics</h2>
      {error && <p role="alert" className="mb-2 text-red-700">{error}</p>}
      {!stats && !error && <p>Loading…</p>}
      {stats && (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          {STAT_ITEMS.map(([key, label]) => (
            <div key={key} className="card">
              <div className="text-3xl font-semibold">{stats[key]}</div>
              <div className="text-sm text-gray-600">{label}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
