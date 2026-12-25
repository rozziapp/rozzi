// Subscription utility functions aligned with backend plans (free, seeker_29, recruiter_99)

export type SubscriptionPlan =
  | 'free'
  | 'seeker_29'
  | 'recruiter_99'
  | 'job-seeker'
  | 'recruiter-plus'
  | 'recruiter-pro';

export interface SubscriptionFeatures {
  // Job posting limits (-1 = unlimited)
  maxJobPosts: number;
  maxJobApplies: number;

  // Premium features
  canBulkDownloadResumes: boolean;
  canSelectMultipleApplicants: boolean;
  canViewUserProfiles: boolean;
  hasAdvancedFiltering: boolean;

  // Access levels
  hasFullPlatformAccess: boolean;
}

const normalizePlan = (plan?: string | null): 'free' | 'seeker_29' | 'recruiter_99' => {
  switch (plan) {
    case 'seeker_29':
    case 'job-seeker':
      return 'seeker_29';
    case 'recruiter_99':
    case 'recruiter-plus':
    case 'recruiter-pro':
      return 'recruiter_99';
    default:
      return 'free';
  }
};

// Get features available for a subscription plan
export const getSubscriptionFeatures = (plan?: string | null): SubscriptionFeatures => {
  switch (normalizePlan(plan)) {
    case 'seeker_29':
      return {
        maxJobPosts: 1,
        maxJobApplies: -1, // unlimited
        canBulkDownloadResumes: false,
        canSelectMultipleApplicants: false,
        canViewUserProfiles: true,
        hasAdvancedFiltering: true,
        hasFullPlatformAccess: false,
      };

    case 'recruiter_99':
      return {
        maxJobPosts: -1, // unlimited
        maxJobApplies: -1, // unlimited
        canBulkDownloadResumes: true,
        canSelectMultipleApplicants: true,
        canViewUserProfiles: true,
        hasAdvancedFiltering: true,
        hasFullPlatformAccess: true,
      };

    case 'free':
    default:
      return {
        maxJobPosts: 1,
        maxJobApplies: 3,
        canBulkDownloadResumes: false,
        canSelectMultipleApplicants: false,
        canViewUserProfiles: true,
        hasAdvancedFiltering: false,
        hasFullPlatformAccess: false,
      };
  }
};

// Check if a given plan has access to a specific boolean feature
export const hasFeatureAccessForPlan = (
  plan: string | null | undefined,
  feature: keyof SubscriptionFeatures
): boolean => {
  const features = getSubscriptionFeatures(plan);
  return Boolean(features[feature]);
};

// Get plan name for display
export const getPlanDisplayName = (plan?: string | null): string => {
  switch (normalizePlan(plan)) {
    case 'free':
      return 'Free Plan';
    case 'seeker_29':
      return 'Seeker 29';
    case 'recruiter_99':
      return 'Recruiter 99';
    default:
      return 'Unknown Plan';
  }
};

// Get upgrade suggestions for locked features
export const getUpgradeMessage = (feature: keyof SubscriptionFeatures): string => {
  switch (feature) {
    case 'canBulkDownloadResumes':
      return 'Upgrade to Recruiter 99 to download all resumes at once!';
    case 'canSelectMultipleApplicants':
      return 'Upgrade to Recruiter 99 to hire or shortlist multiple applicants at once!';
    case 'canViewUserProfiles':
      return 'Upgrade to Recruiter 99 to view detailed user profiles!';
    case 'hasAdvancedFiltering':
      return 'Upgrade to Seeker 29 or Recruiter 99 for advanced filtering options!';
    default:
      return 'Upgrade your plan to unlock this premium feature!';
  }
};
