import { Link } from "react-router-dom";
import { AlertTriangle } from "lucide-react";
import { Button, EmptyState } from "../components/ui/Primitives";

export function NotFoundPage() {
  return (
    <EmptyState
      icon={<AlertTriangle className="h-6 w-6" />}
      title="Page not found"
      description="The page you requested does not exist or may have moved."
      action={
        <Link to="/">
          <Button>Return Home</Button>
        </Link>
      }
    />
  );
}
