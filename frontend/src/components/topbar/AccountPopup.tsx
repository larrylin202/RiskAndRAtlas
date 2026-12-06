import React from 'react';

interface AccountPopupProps {
    action: string;
    handleSubmit: (event: React.FormEvent<HTMLFormElement>) => void;
}

export const AccountPopup: React.FC<AccountPopupProps> = ({action, handleSubmit}) => {
    return (
        <div className="account-popup">
            {action === 'sign-in' && (
                <form className="sign-in" onSubmit={handleSubmit}>
                    <label htmlFor="sign-in">
                        Sign In
                    </label>
                    <input
                        name="username"
                        type="text"
                        placeholder="Enter account username"
                        autoComplete="off"
                    />
                    <input
                        name="password"
                        type="password"
                        placeholder="Enter account password"
                        autoComplete="off"
                    />
                    <button 
                        type="submit"
                        onMouseDown={(event) => event.preventDefault()}
                    >Submit</button>
                </form>
            )}
            {action === 'sign-up' && (
                <form className="sign-up" onSubmit={handleSubmit}>
                    <label htmlFor="sign-up">
                        Sign Up
                    </label>
                    <input
                        name="username"
                        type="text"
                        placeholder="Enter account username"
                        autoComplete="off"
                    />
                    <input
                        name="password"
                        type="password"
                        placeholder="Enter account password"
                        autoComplete="off"
                    />
                    <input
                        name="password-confirm"
                        type="password"
                        placeholder="Confirm account password"
                        autoComplete="off"
                    />
                    <button type="submit" onMouseDown={(event) => event.preventDefault()}>Submit</button>
                </form>
            )}
        </div>
    );
};

export default AccountPopup;