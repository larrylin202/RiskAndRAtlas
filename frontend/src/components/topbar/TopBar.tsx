import React, { useState } from 'react';
import AccountPopup from './AccountPopup';
import { createAccount, signIn, AccountResponse } from '../../services/account';

export type AccountActionState = 
    | {action: 'none'}
    | {action: 'sign-up'}
    | {action: 'sign-in'}

export const TopBar: React.FC = () => {
    const [accountAction, setAccountAction] = useState<AccountActionState>({ action: 'none' });
    const [openAction, setOpenAction] = useState<string | null>(null);
    const [message, setMessage] = useState<string | null>("");
    const [account, setAccount] = useState<AccountResponse | string>("");

    const handleClick = (value: string) => {
        if(value == 'sign-in' && openAction != 'sign-in') {
            setOpenAction('sign-in');
            setAccountAction({action: 'sign-in'});
        }
        else if(value == 'sign-up' && openAction != 'sign-up') {
            setOpenAction('sign-up');
            setAccountAction({action: 'sign-up'});
        }
        else {
            setOpenAction('none');
            setAccountAction({action: 'none'});
        }
    }

    const handleSignUpSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        const formData = new FormData(event.currentTarget);
        
        if(formData.get("password") != formData.get("password-confirm")) {
            setMessage("The two passwords must match")
            return
        }
        const result = await createAccount(formData.get("username") as string, formData.get("password") as string);
        
        setMessage(result)
        setAccountAction({action: "none"})
    }

    const handleSignInSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        const formData = new FormData(event.currentTarget);
        const result = await signIn(formData.get("username") as string, formData.get("password") as string)
        if(typeof result === 'string') {
            setMessage(result as string)
        } else {
            setAccount(result as AccountResponse)
            setMessage("Welcome " + (result as AccountResponse)["username"]  + "!")
            setAccountAction({action: "none"})
        }
    }

    const signOut = () => {
        setAccount("");
        setMessage("Logged out")
    }

    return (
        <div>
            <header className='atlas-topbar'>
                {account === "" && (
                    <div className='atlas-topbar-content'>
                        <p>{message}</p>
                        <button className="sign-up-button" onClick={() => {handleClick('sign-up')}}>Sign Up</button>
                        
                        <button className="sign-in-button" onClick={() => {handleClick('sign-in')}}>Sign In</button>
                    </div>
                )}
                {account !== "" && (
                    <div className='atlas-topbar-content'>
                        <p>{message}</p>
                        <button className="log-out-button" onClick={signOut}>Log Out</button>
                    </div>
                )}
            </header>
            {accountAction.action==="sign-in" && (
                <AccountPopup
                    action={'sign-in'}
                    handleSubmit={handleSignInSubmit}
                ></AccountPopup>
            )}

            {accountAction.action==="sign-up" && (
                <AccountPopup
                    action={'sign-up'}
                    handleSubmit={handleSignUpSubmit}
                ></AccountPopup>
            )}
        </div>
    );
};

export default TopBar;